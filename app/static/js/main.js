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

        const popcorn = document.createElement("div");

        popcorn.textContent = "🍿";
        popcorn.style.position = "fixed";
        popcorn.style.top = "50%";
        popcorn.style.left = "50%";
        popcorn.style.transform = "translate(-50%, -50%)";
        popcorn.style.fontSize = "48px";
        popcorn.style.zIndex = "9999";

        document.body.appendChild(popcorn);

        window.setTimeout(() => {
            window.location.href = button.href;
        }, 800);
    });
});