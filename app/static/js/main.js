"use strict";

console.log("Cinema Stub is ready.");

const issueButton = document.querySelector("[data-issue-submit]");

if (issueButton) {
    const issueForm = issueButton.closest("form");

    issueForm.addEventListener("submit", (event) => {
        event.preventDefault();

        issueButton.disabled = true;
        issueButton.textContent = "発券中...";

        window.setTimeout(() => {
            issueButton.textContent = "発券しました！";

            window.setTimeout(() => {
                issueForm.submit();
            }, 500);
        }, 800);
    });
}

document.querySelectorAll(".watch-button").forEach((button) => {
    button.addEventListener("click", (event) => {
        event.preventDefault();

        if (button.dataset.isAnimating === "true") {
            return;
        }

        button.dataset.isAnimating = "true";
        button.setAttribute("aria-disabled", "true");

        const popcorn = document.createElement("div");
        popcorn.classList.add("popcorn-effect");
        popcorn.textContent = "🍿";

        const kernelCount = 5;

        for (let index = 0; index < kernelCount; index += 1) {
            const kernel = document.createElement("span");

            kernel.classList.add(
                "popcorn-effect__kernel",
                `popcorn-effect__kernel--${index + 1}`
            );

            popcorn.appendChild(kernel);
        }

        document.body.appendChild(popcorn);

        window.setTimeout(() => {
            window.location.href = button.href;
        }, 1000);
    });
});