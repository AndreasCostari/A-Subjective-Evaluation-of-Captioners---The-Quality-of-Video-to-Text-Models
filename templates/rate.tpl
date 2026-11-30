% mapping = {
%     "A": {
%         "caption": trial["caption_" + position_order[0]],
%         "source": trial["source_" + position_order[0]]
%     },
%     "B": {
%         "caption": trial["caption_" + position_order[1]],
%         "source": trial["source_" + position_order[1]]
%     },
%     "C": {
%         "caption": trial["caption_" + position_order[2]],
%         "source": trial["source_" + position_order[2]]
%     },
%     "D": {
%         "caption": trial["caption_" + position_order[3]],
%         "source": trial["source_" + position_order[3]]
%     }
% }

<!DOCTYPE html>
<html>
<head>
    <title>{{title}}</title>

    <style>
        body {
            font-family: Arial, sans-serif;
        }

        .container {
            max-width: 1100px;
            margin: auto;
            text-align: center;
        }

        .caption-box {
            text-align: left;
            margin: 25px 0;
            padding: 15px;
            border: 1px solid #ccc;
            border-radius: 8px;
        }

        .ratings {
            display: flex;
            justify-content: space-between;
            gap: 15px;
            flex-wrap: wrap;
            margin-top: 10px;
        }

        .ratings label {
            cursor: pointer;
        }

        #next-button {
            margin-top: 30px;
            margin-bottom: 40px;
            padding: 12px 30px;
            font-size: 18px;
        }
    </style>
</head>

<body>

<div class="container">

    <h2>
        % if train:
            Training {{stimuli_idx + 1}} / {{stimuli_count}}
        % else:
            Video {{stimuli_idx + 1}} / {{stimuli_count}}
        % end
    </h2>

    <h3>{{question}}</h3>

    <div style="margin: 25px 0;">

        <video
            width="720"
            autoplay
            loop
            muted
            playsinline
        >
            <source
                src="/video/{{trial['video_file']}}"
                type="video/mp4"
            >

            Your browser does not support video playback.
        </video>

    </div>

    <form
        id="rating-form"
        method="POST"
        action="/save_rating?stimuli_idx={{stimuli_idx}}"
    >

        <input type="hidden" name="trial_id" value="{{trial['trial_id']}}">
        <input type="hidden" name="video_id" value="{{trial['video_id']}}">
        <input type="hidden" name="video_index" value="{{trial['index']}}">

        <input type="hidden" name="source_A" value="{{mapping['A']['source']}}">
        <input type="hidden" name="source_B" value="{{mapping['B']['source']}}">
        <input type="hidden" name="source_C" value="{{mapping['C']['source']}}">
        <input type="hidden" name="source_D" value="{{mapping['D']['source']}}">

        % if not train:
            <input type="hidden" name="block" value="{{trial['block']}}">
        % else:
            <input type="hidden" name="block" value="training">
        % end

        <div class="caption-box">
            <h3>Caption A</h3>

            <p>{{mapping["A"]["caption"]}}</p>

            <div class="ratings">
                <label><input type="radio" name="rating_A" value="1"> 1 - Not at all well</label>
                <label><input type="radio" name="rating_A" value="2"> 2 - Slightly well</label>
                <label><input type="radio" name="rating_A" value="3"> 3 - Moderately well</label>
                <label><input type="radio" name="rating_A" value="4"> 4 - Very well</label>
                <label><input type="radio" name="rating_A" value="5"> 5 - Extremely well</label>
            </div>
        </div>


        <div class="caption-box">
            <h3>Caption B</h3>

            <p>{{mapping["B"]["caption"]}}</p>

            <div class="ratings">
                <label><input type="radio" name="rating_B" value="1"> 1 - Not at all well</label>
                <label><input type="radio" name="rating_B" value="2"> 2 - Slightly well</label>
                <label><input type="radio" name="rating_B" value="3"> 3 - Moderately well</label>
                <label><input type="radio" name="rating_B" value="4"> 4 - Very well</label>
                <label><input type="radio" name="rating_B" value="5"> 5 - Extremely well</label>
            </div>
        </div>


        <div class="caption-box">
            <h3>Caption C</h3>

            <p>{{mapping["C"]["caption"]}}</p>

            <div class="ratings">
                <label><input type="radio" name="rating_C" value="1"> 1 - Not at all well</label>
                <label><input type="radio" name="rating_C" value="2"> 2 - Slightly well</label>
                <label><input type="radio" name="rating_C" value="3"> 3 - Moderately well</label>
                <label><input type="radio" name="rating_C" value="4"> 4 - Very well</label>
                <label><input type="radio" name="rating_C" value="5"> 5 - Extremely well</label>
            </div>
        </div>


        <div class="caption-box">
            <h3>Caption D</h3>

            <p>{{mapping["D"]["caption"]}}</p>

            <div class="ratings">
                <label><input type="radio" name="rating_D" value="1"> 1 - Not at all well</label>
                <label><input type="radio" name="rating_D" value="2"> 2 - Slightly well</label>
                <label><input type="radio" name="rating_D" value="3"> 3 - Moderately well</label>
                <label><input type="radio" name="rating_D" value="4"> 4 - Very well</label>
                <label><input type="radio" name="rating_D" value="5"> 5 - Extremely well</label>
            </div>
        </div>


        <button type="button" id="next-button" onclick="checkRatings()">
            Next
        </button>

    </form>

</div>


<script>

function checkRatings() {

    const ratings = [
        "rating_A",
        "rating_B",
        "rating_C",
        "rating_D"
    ];

    for (const rating of ratings) {

        const selected =
            document.querySelector(
                'input[name="' + rating + '"]:checked'
            );

        if (!selected) {
            alert("Please rate all four captions before continuing.");
            return;
        }
    }

    document.getElementById("rating-form").submit();
}

</script>

</body>
</html>