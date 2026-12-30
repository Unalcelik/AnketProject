(function () {
    const forms = document.querySelectorAll(".vote-form");
    if (!forms.length) {
        return;
    }

    function buildResultsList(optionButtons, payload) {
        const textById = new Map();
        const indexById = new Map();

        optionButtons.forEach((btn, idx) => {
            const id = Number(btn.dataset.optionId);
            textById.set(id, btn.dataset.optionText || btn.textContent || "");
            indexById.set(id, btn.dataset.optionIndex || String(idx));
        });

        const list = document.createElement("ul");
        list.className = "poll-results";
        list.setAttribute("aria-label", "Anket sonuçları");

        payload.options.forEach((opt, idx) => {
            const isSelected = opt.id === payload.selected;
            const li = document.createElement("li");
            li.className = isSelected ? "result-item is-selected" : "result-item";
            li.dataset.optionIndex = indexById.get(opt.id) ?? String(idx);

            const bar = document.createElement("div");
            bar.className = "result-bar";
            bar.style.width = opt.percent + "%";
            bar.setAttribute("aria-hidden", "true");

            const content = document.createElement("div");
            content.className = "result-content";

            const textSpan = document.createElement("span");
            textSpan.className = "result-text";
            if (isSelected) {
                const mark = document.createElement("span");
                mark.className = "selected-mark";
                mark.setAttribute("aria-label", "Seçiminiz");
                mark.textContent = "✓ ";
                textSpan.appendChild(mark);
            }
            textSpan.appendChild(document.createTextNode(textById.get(opt.id) || ""));

            const statsSpan = document.createElement("span");
            statsSpan.className = "result-stats";
            statsSpan.textContent = opt.votes + " oy (" + opt.percent + "%)";

            content.appendChild(textSpan);
            content.appendChild(statsSpan);
            li.appendChild(bar);
            li.appendChild(content);
            list.appendChild(li);
        });

        return list;
    }

    forms.forEach((form) => {
        form.addEventListener("submit", async function (event) {
            const submitter = event.submitter;
            if (!(submitter instanceof HTMLButtonElement) || submitter.name !== "option_id") {
                return;
            }

            event.preventDefault();

            const voteArea = form.closest(".poll-vote-area");
            const errorEl = form.querySelector(".vote-error");
            const buttons = Array.from(form.querySelectorAll(".vote-option-btn"));
            const csrfInput = form.querySelector('input[name="csrfmiddlewaretoken"]');
            const csrfToken = csrfInput ? csrfInput.value : "";

            if (errorEl) {
                errorEl.textContent = "";
                errorEl.hidden = true;
            }

            buttons.forEach((btn) => {
                btn.disabled = true;
            });

            const formData = new FormData();
            formData.append("option_id", submitter.value);

            try {
                const response = await fetch(form.action, {
                    method: "POST",
                    headers: {
                        Accept: "application/json",
                        "X-CSRFToken": csrfToken,
                    },
                    body: formData,
                    credentials: "same-origin",
                });

                if (!response.ok) {
                    throw new Error("Oy kaydedilemedi.");
                }

                const payload = await response.json();
                const resultsList = buildResultsList(buttons, payload);
                form.replaceWith(resultsList);

                if (voteArea) {
                    const totalEl = voteArea.querySelector(".poll-total-votes");
                    if (totalEl) {
                        totalEl.textContent = payload.total + " oy";
                    }
                    const liveEl = voteArea.querySelector(".vote-live-status");
                    if (liveEl) {
                        liveEl.textContent = payload.already_voted
                            ? "Bu ankete daha önce oy verdiniz. Güncel sonuçlar gösteriliyor."
                            : "Oyunuz kaydedildi. Toplam " + payload.total + " oy.";
                    }
                }
            } catch (_err) {
                buttons.forEach((btn) => {
                    btn.disabled = false;
                });
                if (errorEl) {
                    errorEl.textContent = "Oy gönderilirken bir hata oluştu. Lütfen tekrar dene.";
                    errorEl.hidden = false;
                }
            }
        });
    });
})();
