"use strict";

console.log("Cinema Stub is ready.");

const stars = document.querySelectorAll(".rating-star");
const ratingInput = document.querySelector("#rating-value");

stars.forEach((star, index) => {
    star.addEventListener("click", () => {
        const selectedRating = star.dataset.value;

        ratingInput.value = selectedRating;

        stars.forEach((currentStar, currentIndex) => {
            if (currentIndex <= index) {
                currentStar.textContent = "★";
                currentStar.style.color = "#9a7428";
            } else {
                currentStar.textContent = "☆";
                currentStar.style.color = "#c8b9a1";
            }
        });
    });
});