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

        const popcornBucket = document.createElement("div");
        popcornBucket.classList.add("popcorn-effect__bucket");

        popcornBucket.innerHTML = `
            <span class="popcorn-effect__puff popcorn-effect__puff--1"></span>
            <span class="popcorn-effect__puff popcorn-effect__puff--2"></span>
            <span class="popcorn-effect__puff popcorn-effect__puff--3"></span>
            <span class="popcorn-effect__puff popcorn-effect__puff--4"></span>
            <span class="popcorn-effect__box"></span>
        `;

        popcorn.appendChild(popcornBucket);

        const kernelCount = 7;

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