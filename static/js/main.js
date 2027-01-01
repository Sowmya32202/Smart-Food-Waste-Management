document.addEventListener("DOMContentLoaded", function () {

    // NGO registration fields

    const roleSelect = document.getElementById("role");

    const ngoFields = document.getElementById("ngoFields");

    if (roleSelect && ngoFields) {

        function updateNgoFields() {

            if (roleSelect.value === "ngo") {

                ngoFields.classList.remove("d-none");

            } else {

                ngoFields.classList.add("d-none");

            }

        }

        roleSelect.addEventListener(
            "change",
            updateNgoFields
        );

        updateNgoFields();

    }


    // Set minimum pickup deadline

    const deadlineInput = document.querySelector(
        'input[name="pickup_deadline"]'
    );

    if (deadlineInput) {

        const now = new Date();

        now.setMinutes(
            now.getMinutes() - now.getTimezoneOffset()
        );

        deadlineInput.min = now.toISOString().slice(0, 16);

    }

});