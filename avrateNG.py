#!/usr/bin/env python3
"""
    AVRateNG main script

    This file is part of AVRateNG.
    AVRateNG is free software: you can redistribute it and/or modify
    it under the terms of the GNU General Public License as published by
    the Free Software Foundation, either version 3 of the License, or
    (at your option) any later version.
    AVRateNG is distributed in the hope that it will be useful,
    but WITHOUT ANY WARRANTY; without even the implied warranty of
    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
    GNU General Public License for more details.
    You should have received a copy of the GNU General Public License
    along with AVRateNG.  If not, see <http://www.gnu.org/licenses/>.
"""
import os
import csv
import sys
import argparse
import json
import threading
import webbrowser
import time
import datetime
import random
from platform import system

# load libs from lib directory
import loader
from log import *
from system import *

import bottle
from bottle import Bottle
from bottle import auth_basic
from bottle import route
from bottle import run
from bottle import install
from bottle import template
from bottle import request
from bottle import redirect
from bottle import response
from bottle import error
from bottle import static_file
from bottle_sqlite import SQLitePlugin
from bottle_config import ConfigPlugin


def check_credentials(username, password):
    """
    check user/password to run the test,
    this is only required if AVRateNG is started on a computer in
    an opem accessible network, because network ports are opened,
    such an open network configuration should be avoided running a test.
    """
    config = ConfigPlugin._config
    validName = config["http_user_name"]
    validPassword = config["http_user_password"]
    return password == validPassword and username == validName

# all prompts should start with uppercase and remove the dots from the end of each prompt
def normalize_caption(text):
    if not text:
        return text

    text = text.strip()

    # Remove periods from the end
    text = text.rstrip(".")

    # Make first character uppercase
    if text:
        text = text[0].upper() + text[1:]

    return text

def load_ui_csv(filename):
    rows = []

    with open(filename, "r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)

        for row in reader:

            for key in [
                "caption_A",
                "caption_B",
                "caption_C",
                "caption_D"
            ]:
                if key in row:
                    row[key] = normalize_caption(row[key])

            rows.append(row)

    return rows

def get_trial_setup(db, config, training=False):

    user_id = int(request.get_cookie("user_id"))

    table_name = (
        "user_training_trial_setup"
        if training
        else "user_formal_trial_setup"
    )

    db.execute(f'''
        CREATE TABLE IF NOT EXISTS {table_name} (
            user_ID INTEGER PRIMARY KEY,
            trial_order TEXT,
            position_orders TEXT,
            timestamp TEXT
        );
    ''')

    row = db.execute(
        f'''
        SELECT trial_order, position_orders
        FROM {table_name}
        WHERE user_ID=?;
        ''',
        (user_id,)
    ).fetchone()

    if row:
        return json.loads(row[0]), json.loads(row[1])

    # -----------------------------
    # Trial order
    # -----------------------------
    if training:

        trial_order = list(
            range(len(config["training_trials"]))
        )

        random.shuffle(trial_order)

        num_trials = len(trial_order)

    else:

        block1 = list(range(0, 25))
        block2 = list(range(25, 50))
        block3 = list(range(50, 75))

        random.shuffle(block1)
        random.shuffle(block2)
        random.shuffle(block3)

        trial_order = block1 + block2 + block3

        num_trials = len(trial_order)

    # -----------------------------
    # Balanced A/B/C/D permutations
    # -----------------------------
    rotations = [
        ["A", "B", "C", "D"],
        ["B", "C", "D", "A"],
        ["C", "D", "A", "B"],
        ["D", "A", "B", "C"]
    ]

    position_orders = []

    while len(position_orders) < num_trials:

        cycle = rotations.copy()
        random.shuffle(cycle)

        position_orders.extend(cycle)

    position_orders = position_orders[:num_trials]

    db.execute(
        f'''
        INSERT INTO {table_name}
        VALUES (?, ?, ?, ?);
        ''',
        (
            user_id,
            json.dumps(trial_order),
            json.dumps(position_orders),
            create_timestamp()
        )
    )

    db.commit()

    return trial_order, position_orders

@route("/play/<stimuli_idx>")
@auth_basic(check_credentials)
def play(db, config, stimuli_idx):
    """
    play a given media file by its index inside the playlist
    """
    stimuli_idx = int(stimuli_idx)
    print("play", stimuli_idx)

    user_id, playlist_idx = get_user_id_playlist(db, config)
    if int(request.get_cookie("training")):
        stimuli_file = config["trainingsplaylist"][stimuli_idx]
    else:
        stimuli_file = config["playlist"][playlist_idx[stimuli_idx]]

    print(stimuli_file)
    if config.get("no_media_playback", False):
        return

    def q(x):
        """ quote the media name for command line usage,
        prevends problems with spaces in media filenames"""
        return "\"" + x + "\""
    stimuli_file = " ".join(map(q, stimuli_file))

    lInfo("play {}".format(stimuli_file))
    if "gray_video" in config:
        stimuli_file = q(config["gray_video"]) + " " + stimuli_file + " " + q(config["gray_video"])
        lInfo("use gray video before and after: {}".format(stimuli_file))
    lInfo("player command")
    print(config["player"].format(filename=stimuli_file))
    shell_call(config["player"].format(filename=stimuli_file))



def get_user_id_playlist(db, config):
    if request.get_cookie("user_id"):
        user_id = int(request.get_cookie("user_id"))
        playlist = json.loads(db.execute('SELECT playlist from user_playlist where user_ID==? ;', (user_id,)).fetchone()[0])
        return user_id, playlist
    """ read user id from database """
    if not db.execute("SELECT * FROM sqlite_master WHERE type='table' AND name='ratings'").fetchone():
        user_id = 1 # if ratings table does not exist: first user_id = 1
    else:
        user_id = int(db.execute('SELECT max(user_ID) from ratings').fetchone()[0]) + 1  # new user_ID is always old (highest) user_ID+1

    playlist = [x for x in range(len(config["playlist"]))]
    if config["shuffle"]:
        random.shuffle(playlist)
    #playlist = playlist[0:config["max_stimuli"]]

    db.execute('CREATE TABLE IF NOT EXISTS user_playlist (user_ID INTEGER PRIMARY KEY, playlist TEXT, timestamp TEXT);')
    db.execute('INSERT INTO user_playlist VALUES (?,?,?);',(user_id, json.dumps(playlist), create_timestamp()))

    # here the current user id is included in the ratings table,
    # to make sure that it is not used by anyone else
    db.execute('CREATE TABLE IF NOT EXISTS ratings (user_ID INTEGER, stimuli_ID TEXT, stimuli_file TEXT, rating_type TEXT, rating TEXT, timestamp TEXT);')
    db.execute('INSERT INTO ratings VALUES (?,?,?,?,?,?);',(user_id, -1, "", "user_registered", -1, create_timestamp()))
    db.commit()
    return user_id, playlist


@route('/')  # Welcome screen
@auth_basic(check_credentials)
def welcome(db, config):
    """
    welcome screen
    """
    user_id, playlist = get_user_id_playlist(db, config)

    response.set_cookie("user_id", str(user_id), path="/")

    # initialize session_state variable (throws error when refreshing the page or going back)
    response.set_cookie("session_state", "0", path="/")
    response.set_cookie("stimuli_done", "0", path="/")
    response.set_cookie("training", "0", path="/")

    # check if training stage is wished and/or training has already finished:
    if config["trainingsplaylist"]: # check if training switch is toggled
        if not request.get_cookie("training_state") == "done": # Cookie that controls if training was already done or is still open
            response.set_cookie("training_state","open", path="/")
            response.set_cookie("training", "1", path="/")

    return template(
        config["template_folder"] + "/welcome.tpl",
        title="AVRateNG",
        user_id=user_id
    )


@route('/start_test')
def start_test(config, db):
    response.set_cookie("training", "0", path="/")
    response.set_cookie("training_state", "done", path="/")
    return template(
        config["template_folder"] + "/start_test.tpl",
        title="AVRateNG"
    )


@route('/training/<stimuli_idx>')
@route('/training/<stimuli_idx>', method="POST")
def training(config, db, stimuli_idx):

    user_id = int(request.get_cookie("user_id"))
    stimuli_idx = int(stimuli_idx)

    trials = config["training_trials"]

    if stimuli_idx >= len(trials):
        redirect('/start_test')
        return

    trial_order, position_orders = get_trial_setup(
        db,
        config,
        training=True
    )

    trial = trials[trial_order[stimuli_idx]]

    position_order = position_orders[stimuli_idx]

    return bottle.template(
        config["template_folder"] + "/rate.tpl",
        title="AVRateNG",
        train=True,
        stimuli_done=stimuli_idx,
        stimuli_idx=stimuli_idx,
        stimuli_count=len(trials),
        trial=trial,
        user_id=user_id,
        position_order=position_order,
        question=config.get(
            "question",
            "How well does each caption describe the visual content of the video?"
        ),
        dev=request.get_cookie("dev") == "1"
    )


@route('/rate/<stimuli_idx>')  # Rating screen with stimuli_idx as variable
@auth_basic(check_credentials)
def rate(db, config, stimuli_idx):

    stimuli_idx = int(stimuli_idx)

    user_id, playlist_idx = get_user_id_playlist(db, config)

    trials = config["formal_trials"]

    if stimuli_idx >= len(trials):
        redirect('/finish')
        return

    trial_order, position_orders = get_trial_setup(
        db,
        config,
        training=False
    )

    trial = trials[trial_order[stimuli_idx]]

    position_order = position_orders[stimuli_idx]

    return template(
        config["template_folder"] + "/rate.tpl",
        title="AVRateNG",
        train=False,
        stimuli_idx=stimuli_idx,
        stimuli_done=stimuli_idx,
        stimuli_count=len(trials),
        trial=trial,
        user_id=user_id,
        position_order=position_order,
        question=config.get(
            "question",
            "How well does each caption describe the visual content of the video?"
        ),
        dev=request.get_cookie("dev") == "1"
    )


@route('/questionnaire')
@auth_basic(check_credentials)
def questionnaire(config):
    """
    show questionnaire if required
    """
    if not config.get("questionnaire", True):
        if int(request.get_cookie("training")) > 0:
            redirect('/training/0')
            return
        return redirect('/rate/0')
    return template(
        config["template_folder"] + "/questionnaire.tpl",
        title="AVRateNG",
        user_id=request.get_cookie("user_id"),
        dev=request.get_cookie("dev") == "1"
    )

@route('/questionnaire', method='POST')
@auth_basic(check_credentials)
def questionnaire_save(db, config):
    """
    saves demographic info into sqlite3 table,
    all user information (user_id is key in tables) are stored as JSON string
    """
    user_id = int(request.get_cookie("user_id"))

    db.execute('CREATE TABLE IF NOT EXISTS info (user_ID, info_json TEXT);')
    db.execute('INSERT INTO info VALUES (?,?);',(user_id, json.dumps(dict(request.forms))))
    db.commit()
    redirect('/instructions')
    return

@route('/instructions')
@auth_basic(check_credentials)
def instructions(config):
    return template(
        config["template_folder"] + "/instructions.tpl",
        title="AVRateNG"
    )

@route('/take_break/<stimuli_idx>')
@auth_basic(check_credentials)
def take_break(config, stimuli_idx):
    """
    show a break screen after N stimuli
    """
    return template(
        config["template_folder"] + "/break.tpl",
        title="AVRateNG",
        stimuli_idx=stimuli_idx
    )


@route('/finish')  # Finish screen
@auth_basic(check_credentials)
def finish(config):
    """
    will be shown after test was completly done
    """
    return template(config["template_folder"] + "/finish.tpl", title="AVRateNG")


@route('/save_rating', method='POST')
@auth_basic(check_credentials)
def save_rating(db, config):

    stimuli_idx = int(request.query.stimuli_idx)
    user_id = int(request.get_cookie("user_id"))
    timestamp = create_timestamp()

    trial_id = request.forms.get("trial_id")
    video_id = request.forms.get("video_id")
    video_index = request.forms.get("video_index")
    block = request.forms.get("block")

    is_training = (
        block == "training"
        or request.get_cookie("training") == "1"
    )  

    ratings = {
        "A": request.forms.get("rating_A"),
        "B": request.forms.get("rating_B"),
        "C": request.forms.get("rating_C"),
        "D": request.forms.get("rating_D")
    }

    sources = {
        "A": request.forms.get("source_A"),
        "B": request.forms.get("source_B"),
        "C": request.forms.get("source_C"),
        "D": request.forms.get("source_D")
    }

    # ---------------------------------------------------------
    # Save ONLY formal evaluation ratings
    # ---------------------------------------------------------

    if not is_training:

        db.execute(
            '''
            CREATE TABLE IF NOT EXISTS caption_ratings (
                user_ID INTEGER,
                trial_ID TEXT,
                video_ID TEXT,
                video_index INTEGER,
                block INTEGER,
                position TEXT,
                source TEXT,
                rating INTEGER,
                timestamp TEXT
            );
            '''
        )

        for position in ["A", "B", "C", "D"]:

            db.execute(
                '''
                INSERT INTO caption_ratings
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
                ''',
                (
                    user_id,
                    trial_id,
                    video_id,
                    int(video_index),
                    int(block),
                    position,
                    sources[position],
                    int(ratings[position]),
                    timestamp
                )
            )

        db.commit()

    # ---------------------------------------------------------
    # Move to next TRAINING trial
    # ---------------------------------------------------------

    if is_training:

        next_idx = stimuli_idx + 1

        if next_idx >= len(config["training_trials"]):
            redirect('/start_test')
            return

        redirect('/training/' + str(next_idx))
        return

    # ---------------------------------------------------------
    # Move to next FORMAL trial
    # ---------------------------------------------------------

    next_idx = stimuli_idx + 1

    response.set_cookie(
        "stimuli_done",
        str(next_idx),
        path="/"
    )

    # Finished all 75
    if next_idx >= len(config["formal_trials"]):
        redirect('/finish')
        return

    # Break after formal videos 25 and 50
    if next_idx in [25, 50]:
        redirect('/take_break/' + str(next_idx))
        return

    redirect('/rate/' + str(next_idx))



@route('/static/<filename:path>',name='static')  # access the stylesheets and static files (JS files,...)
@auth_basic(check_credentials)
def server_static(filename,config):
    """
    needed for routing the static files (CSS)
    """
    this_dir_path = os.path.dirname(os.path.abspath(__file__))
    return static_file(filename, root=this_dir_path + '/'+ config["template_folder"]  +'/static')

@route('/video/<filename:path>')
@auth_basic(check_credentials)
def serve_video(filename):
    this_dir_path = os.path.dirname(os.path.abspath(__file__))

    return static_file(
        filename,
        root=os.path.join(this_dir_path, 'final90_videos')
    )

def server(config, host="127.0.0.1"):
    """
    start the server part of AVRateNG
    """
    install(SQLitePlugin(dbfile='ratings.db'))
    install(ConfigPlugin(config))
    dev = config["development"]
    lInfo("server starting. devmode: " + str(dev))
    if dev:
        run(
            host=host,
            port=config["http_port"],
            debug=True,
            reloader=True,
            fast=True
        )
    else:
        run(
            host=host,
            port=config["http_port"],
            debug=False,
            reloader=False,
            fast=False
        )
    lInfo("server stopped.")


@route('/reset_cookies')
@route('/rc')
@auth_basic(check_credentials)
def reset_cookies(db, config):
    """
    perfrom a reset of the cookies, this is only for internal usage,
    in case AVRateNG needs to be resetted
    """
    for cookie in request.cookies:
        response.set_cookie(cookie, '', expires=0)
    redirect('/')

@route('/dev')
def dev(db, config):
    """
    development mode
    """
    response.set_cookie("dev", "1", path="/")
    redirect('/')


def create_timestamp():
    return str(datetime.datetime.fromtimestamp(time.time()).strftime('%Y-%m-%d %H:%M:%S %f'))  # define timestamp


def get_and_check_playlist(playlistfilename):
    """
    reads playlist and checks if files are existing,
    otherwise an error is shown
    """
    with open(playlistfilename) as playlistfile:
        playlist = []
        for line in playlistfile:
            if line.strip() == "":
                continue
            normalized_video_path = os.path.join(*line.strip().split("/"))
            # check if each video exists
            if " | " in normalized_video_path:
                lInfo("specified multiple videos per playlist entry")
            videos = normalized_video_path.split(" | ")
            for video in videos:
                if not os.path.isfile(video):
                    lError("'{}' is not a valid videofile, please check your playlistfile".format(normalized_video_path))
                    sys.exit(-1)
            playlist.append(videos)
        print("\n".join(map(str, playlist)))
        return playlist
    return -1


def main(params=[]):
    parser = argparse.ArgumentParser(
        description='AVRateNG',
        epilog="stg7 2023",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter
    )
    parser.add_argument('-configfilename', type=str, default="config.json", help='configuration file name')
    parser.add_argument('--standalone', action='store_true', help="run as standalone version")
    parser.add_argument('--development', '-d', action='store_true', help="run in dev mode")

    argsdict = vars(parser.parse_args())
    lInfo("read config {}".format(argsdict["configfilename"]))
    # read config file
    try:
        config = json.loads(read_file(os.path.dirname(os.path.realpath(__file__)) + "/" + argsdict["configfilename"]))
    except Exception as e:
        lError("configuration file 'config.json' is corrupt (not json conform). Error: " + str(e))
        return 1
    config["development"] = argsdict["development"]

    base_dir = os.path.dirname(os.path.realpath(__file__))

    config["training_trials"] = load_ui_csv(
        os.path.join(base_dir, "training_ui.csv")
    )

    config["formal_trials"] = load_ui_csv(
        os.path.join(base_dir, "formal_ui.csv")
    )

    print("Training trials:", len(config["training_trials"]))
    print("Formal trials:", len(config["formal_trials"]))

    lInfo("read playlist {}".format(config["playlist"]))

    config["playlist"] = get_and_check_playlist(config["playlist"])

    if config["training"]:
        config["trainingsplaylist"] = get_and_check_playlist(config["trainingsplaylist"])
    else:
        config["trainingsplaylist"] = None # no training is set

    if any(system().lower().startswith(i) for i in ["linux", "darwin"]):
        lInfo("Detected *nix-like system; using Linux player command")
        config["player"] = config["player_linux"]  # override player command for linux or macOS

    if argsdict["standalone"]:
        # run server in separate thread
        server_thread = threading.Thread(target=server, args=[config])
        server_thread.start()
        # open (default) web browser
        webbrowser.open("http://127.0.0.1:{port}/".format(port=config["http_port"]), new=1, autoraise=True)
        return

    # default case: run in server mode
    server(config, host='0.0.0.0')


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
