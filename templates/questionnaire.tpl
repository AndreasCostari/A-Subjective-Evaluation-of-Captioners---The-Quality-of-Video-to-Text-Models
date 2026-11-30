% rebase('templates/skeleton.tpl', title=title)

<h1 class="mt-5">Questionnaire</h1>

<form method="POST" action="/questionnaire">

    <div class="form-group mb-4">
        <label><strong>What is your age?</strong></label>
        <select class="form-control" name="age" required>
            <option value="" selected disabled>Please choose answer</option>
            <option value="<18">&lt; 18</option>
            <option value="18-24">18 to 24</option>
            <option value="25-29">25 to 29</option>
            <option value="30-39">30 to 39</option>
            <option value="40-49">40 to 49</option>
            <option value="50-59">50 to 59</option>
            <option value="60-69">60 to 69</option>
            <option value="70+">70+</option>
        </select>
    </div>

    <div class="form-group mb-4">
        <label><strong>What is your gender?</strong></label>
        <select class="form-control" name="gender" required>
            <option value="" selected disabled>Please choose answer</option>
            <option value="Male">Male</option>
            <option value="Female">Female</option>
            <option value="Diverse">Diverse</option>
            <option value="Rather not say">Rather not say</option>
        </select>
    </div>

    <hr>

    <div class="form-group mb-4">
        <label>
            <strong>
                Have you previously participated in a perception or subjective quality assessment study?
            </strong>
        </label>
        <select class="form-control" name="previous_study" required>
            <option value="" selected disabled>Please choose answer</option>
            <option value="Yes">Yes</option>
            <option value="No">No</option>
        </select>
    </div>

    <div class="form-group mb-4">
        <label><strong>How is your vision?</strong></label>
        <select class="form-control" name="vision" required>
            <option value="" selected disabled>Please choose answer</option>
            <option value="Normal vision">Normal vision</option>
            <option value="Corrected-to-normal vision">Corrected-to-normal vision (e.g. glasses or contact lenses)</option>
            <option value="Mild visual impairment">Mild visual impairment</option>
            <option value="Significant visual impairment">Significant visual impairment</option>
        </select>
    </div>

    <button class="btn btn-success btn-lg" type="submit">
        Continue
    </button>

</form>