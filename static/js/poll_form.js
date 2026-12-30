(function () {
    const MIN_OPTIONS = 2;
    const MAX_OPTIONS = 5;
    const MAX_OPTION_LENGTH = 80;

    const form = document.getElementById("poll-create-form");
    const container = document.getElementById("options-container");
    const addBtn = document.getElementById("add-option-btn");
    const errorBox = document.getElementById("poll-client-error");

    if (!form || !container || !addBtn) {
        return;
    }

    function showError(message) {
        if (!errorBox) return;
        errorBox.textContent = message;
        errorBox.hidden = false;
    }

    function clearError() {
        if (!errorBox) return;
        errorBox.textContent = "";
        errorBox.hidden = true;
    }

    function updateRows() {
        const rows = container.querySelectorAll(".option-row");
        rows.forEach((row, index) => {
            const input = row.querySelector('input[name="options"]');
            const removeBtn = row.querySelector(".remove-option-btn");
            const num = index + 1;

            if (input) {
                input.placeholder = "Seçenek " + num;
                input.setAttribute("aria-label", "Seçenek " + num);
                input.required = index < MIN_OPTIONS;
            }
            if (removeBtn) {
                removeBtn.disabled = rows.length <= MIN_OPTIONS;
            }
        });

        addBtn.disabled = rows.length >= MAX_OPTIONS;
    }

    function createOptionRow() {
        const row = document.createElement("div");
        row.className = "option-row";

        const input = document.createElement("input");
        input.type = "text";
        input.name = "options";
        input.maxLength = MAX_OPTION_LENGTH;

        const removeBtn = document.createElement("button");
        removeBtn.type = "button";
        removeBtn.className = "btn btn-ghost btn-sm remove-option-btn";
        removeBtn.setAttribute("aria-label", "Seçeneği kaldır");
        removeBtn.textContent = "Kaldır";

        row.appendChild(input);
        row.appendChild(removeBtn);
        return row;
    }

    addBtn.addEventListener("click", function () {
        const count = container.querySelectorAll(".option-row").length;
        if (count >= MAX_OPTIONS) {
            return;
        }
        const row = createOptionRow();
        container.appendChild(row);
        updateRows();
        const input = row.querySelector('input[name="options"]');
        if (input) {
            input.focus();
        }
    });

    container.addEventListener("click", function (event) {
        const target = event.target;
        if (!(target instanceof HTMLElement) || !target.classList.contains("remove-option-btn")) {
            return;
        }
        const rows = container.querySelectorAll(".option-row");
        if (rows.length <= MIN_OPTIONS) {
            return;
        }
        const row = target.closest(".option-row");
        if (row) {
            row.remove();
            updateRows();
        }
    });

    form.addEventListener("submit", function (event) {
        clearError();

        const questionInput = form.querySelector('input[name="question"]');
        const question = questionInput ? questionInput.value.trim() : "";
        if (question.length < 5 || question.length > 200) {
            event.preventDefault();
            showError("Soru 5 ile 200 karakter arasında olmalıdır.");
            return;
        }

        const inputs = container.querySelectorAll('input[name="options"]');
        const values = [];
        inputs.forEach((input) => {
            const trimmed = input.value.trim();
            if (trimmed) {
                values.push(trimmed);
            }
        });

        if (values.length < MIN_OPTIONS) {
            event.preventDefault();
            showError("En az 2 seçenek girmelisiniz.");
            return;
        }

        if (values.length > MAX_OPTIONS) {
            event.preventDefault();
            showError("En fazla 5 seçenek girebilirsiniz.");
            return;
        }

        const seen = new Set();
        for (const value of values) {
            if (value.length > MAX_OPTION_LENGTH) {
                event.preventDefault();
                showError("Her seçenek en fazla 80 karakter olabilir.");
                return;
            }
            const key = value.toLocaleLowerCase("tr-TR");
            if (seen.has(key)) {
                event.preventDefault();
                showError("Aynı ankette tekrar eden seçenekler olamaz.");
                return;
            }
            seen.add(key);
        }
    });

    updateRows();
})();
