"use strict";

console.log("Cinema Stub is ready.");

const prefersReducedMotion = window.matchMedia(
    "(prefers-reduced-motion: reduce)"
).matches;

document.querySelectorAll("[data-date-input]").forEach((input) => {
    const display = input.parentElement?.querySelector(
        "[data-date-display]"
    );

    if (!display) {
        return;
    }

    input.parentElement.classList.add("has-custom-date-display");

    const updateDateDisplay = () => {
        const [year, month, day] = input.value.split("-");
        const hasCompleteDate = Boolean(year && month && day);

        display.textContent = hasCompleteDate
            ? `${year}/${month}/${day}`
            : "YYYY/MM/DD";

        display.classList.toggle("is-empty", !hasCompleteDate);
    };

    input.addEventListener("input", updateDateDisplay);
    input.addEventListener("change", updateDateDisplay);

    updateDateDisplay();
});

// Announce server-rendered notifications after the live regions exist.
const announceFlashMessages = () => {
    const statusAnnouncer = document.querySelector(
        "#app-status-announcer"
    );

    const alertAnnouncer = document.querySelector(
        "#app-alert-announcer"
    );

    const messages = Array.from(
        document.querySelectorAll(
            ".toast-message[data-announcement-category]"
        )
    );

    if (!statusAnnouncer || !alertAnnouncer || !messages.length) {
        return;
    }

    messages.forEach((message, index) => {
        const category = message.dataset.announcementCategory;
        const announcer = category === "error"
            ? alertAnnouncer
            : statusAnnouncer;

        window.setTimeout(() => {
            announcer.textContent = "";

            window.requestAnimationFrame(() => {
                announcer.textContent = message.textContent.trim();
            });
        }, 400 + (index * 500));
    });
};

window.addEventListener("load", announceFlashMessages);

// Show strong focus rings for keyboard use, not after pointer taps.
document.addEventListener("keydown", (event) => {
    if (event.key === "Tab") {
        document.documentElement.classList.add(
            "is-keyboard-navigation"
        );
    }
});

document.addEventListener("pointerdown", () => {
    document.documentElement.classList.remove(
        "is-keyboard-navigation"
    );
});

const hasFutureWatchDate = (form) => {
    const watchDate = form.querySelector(
        '[name="watch_date"]'
    )?.value;

    if (!watchDate) {
        return false;
    }

    const todayParts = new Intl.DateTimeFormat(
        "en-US",
        {
            timeZone: "Asia/Tokyo",
            year: "numeric",
            month: "2-digit",
            day: "2-digit",
        }
    ).formatToParts(new Date());

    const todayValues = Object.fromEntries(
        todayParts.map((part) => [part.type, part.value])
    );
    const todayInJapan = [
        todayValues.year,
        todayValues.month,
        todayValues.day,
    ].join("-");

    return watchDate > todayInJapan;
};

const issueButton = document.querySelector("[data-issue-submit]");

if (issueButton) {
    const issueForm = issueButton.closest("form");

    issueForm.addEventListener("submit", (event) => {
        if (hasFutureWatchDate(issueForm)) {
            return;
        }

        event.preventDefault();

        issueButton.disabled = true;
        issueButton.textContent = "ISSUING...";

        window.setTimeout(() => {
            issueButton.textContent = "TICKET ISSUED!";

            window.setTimeout(() => {
                issueForm.submit();
            }, 500);
        }, 800);
    });
}

const editButton = document.querySelector("[data-edit-submit]");

if (editButton) {
    const editForm = editButton.closest("form");

    editForm.addEventListener("submit", (event) => {
        if (hasFutureWatchDate(editForm)) {
            return;
        }

        event.preventDefault();

        editButton.disabled = true;
        editButton.textContent = "UPDATING...";

        window.setTimeout(() => {
            editButton.textContent = "TICKET UPDATED!";

            window.setTimeout(() => {
                editForm.submit();
            }, 500);
        }, 800);
    });
}

const watchListSearchButton = document.querySelector(
    "[data-watch-list-search-submit]"
);

if (watchListSearchButton) {
    const watchListSearchForm =
        watchListSearchButton.closest("form");

    watchListSearchForm.addEventListener("submit", (event) => {
        if (watchListSearchForm.dataset.submitting === "true") {
            event.preventDefault();
            return;
        }

        event.preventDefault();

        watchListSearchForm.dataset.submitting = "true";
        watchListSearchButton.disabled = true;
        watchListSearchButton.setAttribute("aria-busy", "true");
        watchListSearchButton.textContent = "ADD…";

        const statusAnnouncer = document.querySelector(
            "#app-status-announcer"
        );

        if (statusAnnouncer) {
            statusAnnouncer.textContent =
                "Searching for movies.";
        }

        window.setTimeout(() => {
            watchListSearchForm.submit();
        }, 650);
    });
}

const watchListTools = document.querySelector(
    "[data-watch-list-tools]"
);

if (watchListTools) {
    const searchOpenButton = watchListTools.querySelector(
        "[data-watch-list-search-open]"
    );
    const searchCloseButton = watchListTools.querySelector(
        "[data-watch-list-search-close]"
    );
    const searchForm = watchListTools.querySelector(
        "[data-watch-list-search-form]"
    );
    const searchInput = searchForm?.querySelector("#title");
    const searchResults = searchForm?.querySelector(
        "#watch-autocomplete-results"
    );

    const openWatchListSearch = () => {
        watchListTools.classList.add("is-searching");
        searchOpenButton?.setAttribute("aria-expanded", "true");

        window.requestAnimationFrame(() => {
            searchInput?.focus();
        });
    };

    const closeWatchListSearch = () => {
        if (searchInput) {
            searchInput.value = "";
            searchInput.setAttribute("aria-expanded", "false");
        }

        if (searchResults) {
            searchResults.replaceChildren();
            searchResults.style.display = "none";
        }

        watchListTools.classList.remove("is-searching");
        searchOpenButton?.setAttribute("aria-expanded", "false");
        searchOpenButton?.focus();
    };

    watchListTools.classList.add("is-collapsible");
    searchOpenButton?.addEventListener("click", openWatchListSearch);
    searchCloseButton?.addEventListener("click", closeWatchListSearch);

    searchInput?.addEventListener("keydown", (event) => {
        if (event.key === "Escape") {
            event.preventDefault();
            closeWatchListSearch();
        }
    });
}

const randomPickButton = document.querySelector(
    "[data-random-pick-button]"
);
const randomPickDialog = document.querySelector(
    "[data-random-pick-dialog]"
);

if (randomPickButton && randomPickDialog) {
    const eligibleCards = Array.from(
        document.querySelectorAll(
            '[data-random-pick-eligible="true"]'
        )
    );
    const closeButton = randomPickDialog.querySelector(
        "[data-random-pick-close]"
    );
    const againButton = randomPickDialog.querySelector(
        "[data-random-pick-again]"
    );
    const pickedTitle = randomPickDialog.querySelector(
        "[data-random-pick-title]"
    );
    const pickedDate = randomPickDialog.querySelector(
        "[data-random-pick-date]"
    );
    const pickedPoster = randomPickDialog.querySelector(
        "[data-random-pick-poster]"
    );
    const posterPlaceholder = randomPickDialog.querySelector(
        "[data-random-pick-poster-placeholder]"
    );
    const watchedLink = randomPickDialog.querySelector(
        "[data-random-pick-watched]"
    );
    let previousCard = null;

    const chooseRandomCard = () => {
        const choices = eligibleCards.length > 1
            ? eligibleCards.filter((card) => card !== previousCard)
            : eligibleCards;

        if (!choices.length) {
            return;
        }

        const pickedCard = choices[
            Math.floor(Math.random() * choices.length)
        ];
        const sourcePoster = pickedCard.querySelector(
            ".watch-card__poster-image"
        );
        const sourceTitle = pickedCard.querySelector(
            ".watch-card__title"
        );
        const sourceDate = pickedCard.querySelector(
            ".watch-card__release-year"
        );
        const sourceWatchedLink = pickedCard.querySelector(
            ".watch-card__watched"
        );

        previousCard = pickedCard;
        pickedTitle.textContent = sourceTitle?.textContent.trim() || "";
        pickedDate.textContent = sourceDate?.textContent.trim() || "";
        watchedLink.href = sourceWatchedLink?.href || "#";

        if (sourcePoster) {
            pickedPoster.src = sourcePoster.src;
            pickedPoster.alt = sourcePoster.alt;
            pickedPoster.hidden = false;
            posterPlaceholder.hidden = true;
        } else {
            pickedPoster.removeAttribute("src");
            pickedPoster.alt = "";
            pickedPoster.hidden = true;
            posterPlaceholder.hidden = false;
        }

        const statusAnnouncer = document.querySelector(
            "#app-status-announcer"
        );

        if (statusAnnouncer) {
            statusAnnouncer.textContent =
                `Tonight's pick: ${pickedTitle.textContent}`;
        }
    };

    const openRandomPick = () => {
        chooseRandomCard();

        if (typeof randomPickDialog.showModal === "function") {
            randomPickDialog.showModal();
        } else {
            randomPickDialog.setAttribute("open", "");
        }
    };

    const closeRandomPick = () => {
        if (typeof randomPickDialog.close === "function") {
            randomPickDialog.close();
        } else {
            randomPickDialog.removeAttribute("open");
        }

        randomPickButton.focus();
    };

    randomPickButton.addEventListener("click", openRandomPick);
    againButton?.addEventListener("click", chooseRandomCard);
    closeButton?.addEventListener("click", closeRandomPick);

    randomPickDialog.addEventListener("click", (event) => {
        if (event.target === randomPickDialog) {
            closeRandomPick();
        }
    });
}

// =========================
// Five Star Effect
// =========================

document.querySelectorAll(".movie-form__rating-preview").forEach((rating) => {
    const ratingInputs = rating.querySelectorAll(
        ".movie-form__rating-input"
    );

    const stars = Array.from(
        rating.querySelectorAll(".rating-star")
    ).reverse();

    stars.forEach((star, index) => {
        star.style.setProperty("--rating-star-index", index);
    });

    ratingInputs.forEach((input) => {
        input.addEventListener("change", () => {
            if (input.value !== "5") {
                return;
            }

            rating.classList.remove("is-five-star-burst");

            const oldSparkles = rating.querySelector(
                ".five-star-sparkles"
            );

            oldSparkles?.remove();

            const sparkles = document.createElement("span");
            sparkles.classList.add("five-star-sparkles");
            sparkles.setAttribute("aria-hidden", "true");

            for (let index = 1; index <= 8; index += 1) {
                const sparkle = document.createElement("span");

                sparkle.classList.add(
                    "five-star-sparkles__piece",
                    `five-star-sparkles__piece--${index}`
                );

                sparkle.textContent = "✦";
                sparkles.appendChild(sparkle);
            }

            rating.appendChild(sparkles);

            window.requestAnimationFrame(() => {
                rating.classList.add("is-five-star-burst");
            });

            window.setTimeout(() => {
                rating.classList.remove("is-five-star-burst");
                sparkles.remove();
            }, 850);
        });
    });
});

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
        const starCount = 3;

        for (let index = 0; index < starCount; index += 1) {
            const star = document.createElement("span");

            star.classList.add(
                "popcorn-effect__star",
                `popcorn-effect__star--${index + 1}`
            );

            star.textContent = "★";
            star.setAttribute("aria-hidden", "true");

            popcorn.appendChild(star);
        }

        const sparkleCount = 6;
        const sparkles = ["✦", "✧"];

        for (let index = 0; index < sparkleCount; index += 1) {
            const sparkle = document.createElement("span");

            sparkle.classList.add(
                "popcorn-effect__sparkle",
                `popcorn-effect__sparkle--${index + 1}`
            );

            sparkle.textContent =
                sparkles[Math.floor(Math.random() * sparkles.length)];

            sparkle.setAttribute("aria-hidden", "true");

            popcorn.appendChild(sparkle);
        }

        document.body.appendChild(popcorn);

        window.setTimeout(() => {
            window.location.href = button.href;
        }, 1000);
    });
});

// =========================
// Watch List Remove
// =========================

document.querySelectorAll("[data-watch-remove-form]").forEach(
    (form) => {
        const button = form.querySelector(
            "[data-watch-remove-button]"
        );

        if (!button) {
            return;
        }

        form.addEventListener("submit", (event) => {
            event.preventDefault();

            if (form.dataset.submitting === "true") {
                return;
            }

            form.dataset.submitting = "true";

            button.disabled = true;
            button.setAttribute("aria-busy", "true");
            button.setAttribute(
                "aria-label",
                "Removing from Watch List"
            );
            button.textContent = "REMOVE…";

            const statusAnnouncer = document.querySelector(
                "#app-status-announcer"
            );

            if (statusAnnouncer) {
                statusAnnouncer.textContent =
                    "Removing movie from Watch List.";
            }

            window.setTimeout(() => {
                form.submit();
            }, 350);
        });
    }
);

document.querySelectorAll(".favorite-button").forEach((button) => {
    button.addEventListener("click", (event) => {
        const isFavorite = button.classList.contains(
            "movie-card__favorite-button--active"
        );

        if (isFavorite) {
            return;
        }

        event.preventDefault();

        if (button.dataset.isAnimating === "true") {
            return;
        }

        button.dataset.isAnimating = "true";
        button.disabled = true;

        const favoriteForm = button.closest("form");

        const confetti = document.createElement("div");
        confetti.classList.add("favorite-confetti");

        const rect = button.getBoundingClientRect();

        confetti.style.left = `${rect.left + rect.width / 2}px`;
        confetti.style.top = `${rect.top + rect.height / 2}px`;

        const confettiPieceCount = 9;
        const heartCount = 5;
        const pieceCount = confettiPieceCount + heartCount;

        for (let index = 0; index < pieceCount; index += 1) {
            const piece = document.createElement("span");

            piece.classList.add(
                "favorite-confetti__piece",
                `favorite-confetti__piece--${index + 1}`
            );

            if (index >= confettiPieceCount) {
                piece.classList.add(
                    "favorite-confetti__piece--heart"
                );
                piece.textContent = "♥";
            }

            confetti.appendChild(piece);
        }

        document.body.appendChild(confetti);

        window.setTimeout(() => {
            confetti.remove();
            favoriteForm.submit();
        }, 800);
    });
});

// =========================
// Ticket Share
// =========================

const showShareFeedback = (message) => {
    let container = document.querySelector(".toast-container");

    if (!container) {
        container = document.createElement("div");
        container.classList.add("toast-container");
        document.body.appendChild(container);
    }

    const toast = document.createElement("div");
    toast.classList.add("toast-message", "toast-message--success");
    toast.setAttribute("role", "status");
    toast.textContent = message;

    container.appendChild(toast);

    window.setTimeout(() => {
        toast.classList.add("toast-message--hide");

        window.setTimeout(() => {
            toast.remove();

            if (!container.children.length) {
                container.remove();
            }
        }, 300);
    }, 2200);
};

const copyShareText = async (text) => {
    if (navigator.clipboard && window.isSecureContext) {
        try {
            await navigator.clipboard.writeText(text);
            return true;
        } catch (error) {
            // Use the textarea fallback below.
        }
    }

    const textarea = document.createElement("textarea");
    textarea.value = text;
    textarea.setAttribute("readonly", "");
    textarea.style.position = "fixed";
    textarea.style.opacity = "0";
    textarea.style.pointerEvents = "none";

    document.body.appendChild(textarea);
    textarea.select();
    textarea.setSelectionRange(0, textarea.value.length);

    let copied = false;

    try {
        copied = document.execCommand("copy");
    } catch (error) {
        copied = false;
    }

    textarea.remove();

    return copied;
};

const drawRoundedRectangle = (
    context,
    x,
    y,
    width,
    height,
    radius
) => {
    const safeRadius = Math.min(radius, width / 2, height / 2);

    context.beginPath();
    context.moveTo(x + safeRadius, y);
    context.lineTo(x + width - safeRadius, y);
    context.quadraticCurveTo(
        x + width,
        y,
        x + width,
        y + safeRadius
    );
    context.lineTo(x + width, y + height - safeRadius);
    context.quadraticCurveTo(
        x + width,
        y + height,
        x + width - safeRadius,
        y + height
    );
    context.lineTo(x + safeRadius, y + height);
    context.quadraticCurveTo(
        x,
        y + height,
        x,
        y + height - safeRadius
    );
    context.lineTo(x, y + safeRadius);
    context.quadraticCurveTo(x, y, x + safeRadius, y);
    context.closePath();
};

const fitCanvasText = (
    context,
    text,
    maxWidth,
    maximumSize,
    minimumSize,
    weight = 700
) => {
    let size = maximumSize;

    while (size > minimumSize) {
        context.font =
            `${weight} ${size}px "Helvetica Neue", Arial, sans-serif`;

        if (context.measureText(text).width <= maxWidth) {
            return text;
        }

        size -= 2;
    }

    context.font =
        `${weight} ${minimumSize}px "Helvetica Neue", Arial, sans-serif`;

    let fittedText = text;

    while (
        fittedText.length > 1 &&
        context.measureText(`${fittedText}…`).width > maxWidth
    ) {
        fittedText = fittedText.slice(0, -1);
    }

    return `${fittedText}…`;
};

const wrapCanvasText = (context, text, maxWidth, maxLines) => {
    const characters = Array.from(text);
    const lines = [];
    const prohibitedLineStart =
        /^[、。，．！？!?,.:：；」』】）\]｝}〉》”’]/;
    let currentLine = "";
    let wasTruncated = false;

    characters.forEach((character) => {
        if (wasTruncated) {
            return;
        }

        if (character === "\n") {
            lines.push(currentLine);
            currentLine = "";

            if (lines.length === maxLines) {
                wasTruncated = true;
            }

            return;
        }

        const nextLine = `${currentLine}${character}`;

        if (
            currentLine &&
            context.measureText(nextLine).width > maxWidth
        ) {
            if (prohibitedLineStart.test(character)) {
                currentLine = nextLine;
            } else {
                lines.push(currentLine);
                currentLine = character;
            }

            if (lines.length === maxLines) {
                wasTruncated = true;
            }
        } else {
            currentLine = nextLine;
        }
    });

    if (!wasTruncated && currentLine && lines.length < maxLines) {
        lines.push(currentLine);
    }

    if (wasTruncated && lines.length) {
        let finalLine = lines[maxLines - 1].replace(/\s+$/, "");

        while (
            finalLine.length > 1 &&
            context.measureText(`${finalLine}…`).width > maxWidth
        ) {
            finalLine = finalLine.slice(0, -1);
        }

        lines[maxLines - 1] = `${finalLine}…`;
    }

    return lines.slice(0, maxLines);
};

const fitMemoryLines = (context, text, maxWidth) => {
    const punctuationOnly =
        /^[\s、。，．！？!?,.:：；」』】）\]｝}〉》“”‘’]+$/;
    let fontSize = 34;
    let lines = [];

    while (fontSize >= 28) {
        context.font =
            `500 ${fontSize}px "Helvetica Neue", Arial, sans-serif`;

        lines = wrapCanvasText(context, text, maxWidth, 2);

        const hasOverwideLine = lines.some(
            (line) =>
                context.measureText(line).width >
                maxWidth * 1.02
        );

        const hasOrphanedPunctuation =
            lines.length > 1 &&
            punctuationOnly.test(lines[lines.length - 1]);

        if (!hasOverwideLine && !hasOrphanedPunctuation) {
            break;
        }

        fontSize -= 2;
    }

    return {
        fontSize: Math.max(fontSize, 28),
        lines,
    };
};

const createTicketShareFile = ({
    title,
    date,
    memory,
    viewingMethod,
    rating,
    ticketNumber,
}) => {
    const canvas = document.createElement("canvas");
    canvas.width = 1200;
    canvas.height = 630;

    const context = canvas.getContext("2d");

    if (!context) {
        throw new Error("Canvas is not supported.");
    }

    const colors = {
        background: "#f1e8d8",
        paper: "#fffdf8",
        text: "#25211e",
        muted: "#6f655b",
        accent: "#8f3f46",
        gold: "#8a6a2a",
    };

    const ticket = {
        x: 48,
        y: 60,
        width: 1104,
        height: 510,
        radius: 18,
    };

    const ticketMiddle = ticket.y + ticket.height / 2;
    const perforationX = 842;

    context.fillStyle = colors.background;
    context.fillRect(0, 0, canvas.width, canvas.height);

    drawRoundedRectangle(
        context,
        ticket.x,
        ticket.y,
        ticket.width,
        ticket.height,
        ticket.radius
    );
    context.fillStyle = colors.paper;
    context.fill();
    context.lineWidth = 3;
    context.strokeStyle = colors.text;
    context.stroke();

    context.save();
    context.beginPath();
    context.rect(
        ticket.x,
        ticket.y,
        ticket.width,
        ticket.height
    );
    context.clip();

    [ticket.x, ticket.x + ticket.width].forEach((notchX) => {
        context.beginPath();
        context.arc(notchX, ticketMiddle, 24, 0, Math.PI * 2);
        context.fillStyle = colors.background;
        context.fill();
        context.lineWidth = 3;
        context.strokeStyle = colors.text;
        context.stroke();
    });

    context.restore();

    context.save();
    context.setLineDash([12, 11]);
    context.lineWidth = 3;
    context.strokeStyle = "rgba(95, 86, 74, 0.5)";
    context.beginPath();
    context.moveTo(perforationX, ticket.y + 26);
    context.lineTo(
        perforationX,
        ticket.y + ticket.height - 26
    );
    context.stroke();
    context.restore();

    context.fillStyle = colors.gold;
    context.font =
        '600 23px "Helvetica Neue", Arial, sans-serif';
    context.fillText("CINEMA STUB", 96, 120);

    context.textAlign = "right";
    context.fillText("ADMIT ONE", perforationX - 44, 120);
    context.textAlign = "left";

    const fittedTitle = fitCanvasText(
        context,
        title,
        690,
        64,
        34,
        700
    );

    context.fillStyle = colors.text;
    context.fillText(fittedTitle, 96, 220);

    context.fillStyle = colors.gold;
    context.font =
        '500 48px "Helvetica Neue", Arial, sans-serif';
    context.fillText("★".repeat(rating), 96, 294);

    if (memory) {
        context.fillStyle = colors.gold;
        context.font =
            '600 18px "Helvetica Neue", Arial, sans-serif';
        context.fillText("MEMORY", 96, 350);

        context.fillStyle = colors.text;
        const memoryLayout = fitMemoryLines(
            context,
            `“${memory}”`,
            690
        );

        context.font =
            `500 ${memoryLayout.fontSize}px "Helvetica Neue", Arial, sans-serif`;

        const memoryLineHeight =
            Math.round(memoryLayout.fontSize * 1.35);

        memoryLayout.lines.forEach((line, index) => {
            context.fillText(
                line,
                96,
                397 + index * memoryLineHeight
            );
        });
    }

    context.fillStyle = colors.muted;
    context.font =
        '600 22px "Helvetica Neue", Arial, sans-serif';
    context.fillText(viewingMethod, 96, 520);

    context.textAlign = "right";
    context.fillText(date, perforationX - 44, 520);
    context.textAlign = "left";

    context.fillStyle = colors.accent;
    context.font =
        '600 20px "Helvetica Neue", Arial, sans-serif';
    context.fillText("TICKET", 890, 120);

    context.fillStyle = colors.text;
    context.font =
        '700 29px "Helvetica Neue", Arial, sans-serif';
    context.fillText(`#${ticketNumber}`, 890, 165);

    let barcodeSeed = Array.from(
        `${ticketNumber}${title}`
    ).reduce(
        (total, character) =>
            (total + character.charCodeAt(0)) % 2147483647,
        17
    );

    let barcodeX = 890;
    const barcodeY = 245;
    const barcodeHeight = 150;

    context.fillStyle = colors.text;

    for (let index = 0; index < 38; index += 1) {
        barcodeSeed =
            (barcodeSeed * 48271) % 2147483647;

        const lineWidth =
            barcodeSeed % 4 === 0 ? 5 : 2;

        if (barcodeX + lineWidth > 1095) {
            break;
        }

        context.fillRect(
            barcodeX,
            barcodeY,
            lineWidth,
            barcodeHeight
        );

        barcodeX += lineWidth + 3 + (barcodeSeed % 3);
    }

    context.fillStyle = colors.muted;
    context.font =
        '500 16px "Helvetica Neue", Arial, sans-serif';
    context.fillText("A CINEMA MEMORY", 890, 430);

    context.fillStyle = colors.accent;
    context.font =
        '700 25px "Helvetica Neue", Arial, sans-serif';
    context.fillText("CINEMA STUB", 890, 510);

    const dataUrl = canvas.toDataURL("image/png");
    const binary = window.atob(dataUrl.split(",")[1]);
    const bytes = new Uint8Array(binary.length);

    for (let index = 0; index < binary.length; index += 1) {
        bytes[index] = binary.charCodeAt(index);
    }

    const safeTitle =
        title
            .replace(/[\\/:*?"<>|]/g, "")
            .trim()
            .slice(0, 40) || "movie";

    return new File(
        [bytes],
        `cinema-stub-${safeTitle}.png`,
        { type: "image/png" }
    );
};

const downloadTicketShareFile = (file) => {
    const downloadUrl = URL.createObjectURL(file);
    const link = document.createElement("a");

    link.href = downloadUrl;
    link.download = file.name;
    link.hidden = true;

    document.body.appendChild(link);
    link.click();
    link.remove();

    window.setTimeout(() => {
        URL.revokeObjectURL(downloadUrl);
    }, 1000);
};

document.querySelectorAll("[data-share-ticket]").forEach((button) => {
    button.addEventListener("click", async () => {
        if (button.dataset.isSharing === "true") {
            return;
        }

        const title = button.dataset.shareTitle || "Untitled";
        const date = button.dataset.shareDate || "";
        const memory = button.dataset.shareMemory || "";
        const viewingMethod =
            button.dataset.shareViewingMethod || "CINEMA";
        const ticketNumber =
            button.dataset.shareTicketNumber || "000000";

        const rating = Math.max(
            0,
            Math.min(5, Number(button.dataset.shareRating) || 0)
        );

        const shareText = [
            `🎬 ${title}`,
            "★".repeat(rating),
            memory ? `“${memory}”` : "",
            [viewingMethod, date].filter(Boolean).join(" · "),
            "#CinemaStub",
        ]
            .filter(Boolean)
            .join("\n");

        button.dataset.isSharing = "true";
        button.disabled = true;

        try {
            const ticketFile = createTicketShareFile({
                title,
                date,
                memory,
                viewingMethod,
                rating,
                ticketNumber,
            });

            const canShareTicketFile =
                navigator.share &&
                navigator.canShare &&
                navigator.canShare({
                    files: [ticketFile],
                });

            if (canShareTicketFile) {
                await navigator.share({
                    title: `Cinema Stub — ${title}`,
                    text: shareText,
                    files: [ticketFile],
                });
                return;
            }

            downloadTicketShareFile(ticketFile);

            const copied = await copyShareText(shareText);

            showShareFeedback(
                copied
                    ? "TICKET SAVED · TEXT COPIED"
                    : "TICKET IMAGE SAVED"
            );
        } catch (error) {
            if (error && error.name === "AbortError") {
                return;
            }

            const copied = await copyShareText(shareText);

            showShareFeedback(
                copied
                    ? "SHARE TEXT COPIED"
                    : "COULD NOT SHARE THIS TICKET"
            );
        } finally {
            button.dataset.isSharing = "false";
            button.disabled = false;
        }
    });
});

// =========================
// Ticket Action Menu
// =========================

const ticketMenuButtons = document.querySelectorAll(
    "[data-ticket-menu-button]"
);

function closeTicketMenus(exceptButton = null) {
    ticketMenuButtons.forEach((button) => {
        if (button === exceptButton) {
            return;
        }

        const menuId = button.getAttribute("aria-controls");
        const menu = menuId
            ? document.getElementById(menuId)
            : null;

        button.setAttribute("aria-expanded", "false");

        if (menu) {
            menu.hidden = true;
        }
    });
}

ticketMenuButtons.forEach((button) => {
    button.addEventListener("click", (event) => {
        event.stopPropagation();

        const menuId = button.getAttribute("aria-controls");
        const menu = menuId
            ? document.getElementById(menuId)
            : null;

        if (!menu) {
            return;
        }

        const willOpen = menu.hidden;

        closeTicketMenus();

        menu.hidden = !willOpen;
        button.setAttribute(
            "aria-expanded",
            String(willOpen)
        );
    });
});

document.addEventListener("click", (event) => {
    if (event.target.closest("[data-ticket-menu]")) {
        return;
    }

    closeTicketMenus();
});

document.addEventListener("keydown", (event) => {
    if (event.key !== "Escape") {
        return;
    }

    const openButton = Array.from(ticketMenuButtons).find(
        (button) =>
            button.getAttribute("aria-expanded") === "true"
    );

    closeTicketMenus();

    /* キーボード操作時は︙ボタンへ戻す */
    openButton?.focus();
});

/* 横スワイプ・スクロール開始時にメニューを閉じる */
const ticketMenuCollectionList = document.querySelector(
    ".start-card--collection ul"
);

if (ticketMenuCollectionList) {
    let menuTouchStartX = null;
    let menuTouchStartY = null;

    const resetMenuTouchPosition = () => {
        menuTouchStartX = null;
        menuTouchStartY = null;
    };

    ticketMenuCollectionList.addEventListener(
        "touchstart",
        (event) => {
            if (event.touches.length !== 1) {
                resetMenuTouchPosition();
                return;
            }

            menuTouchStartX = event.touches[0].clientX;
            menuTouchStartY = event.touches[0].clientY;
        },
        { passive: true }
    );

    ticketMenuCollectionList.addEventListener(
        "touchmove",
        (event) => {
            if (
                menuTouchStartX === null
                || menuTouchStartY === null
                || event.touches.length !== 1
            ) {
                return;
            }

            const distanceX =
                event.touches[0].clientX - menuTouchStartX;

            const distanceY =
                event.touches[0].clientY - menuTouchStartY;

            const isHorizontalSwipe =
                Math.abs(distanceX) >= 8
                && Math.abs(distanceX) > Math.abs(distanceY);

            if (isHorizontalSwipe) {
                closeTicketMenus();
                resetMenuTouchPosition();
            }
        },
        { passive: true }
    );

    ticketMenuCollectionList.addEventListener(
        "touchend",
        resetMenuTouchPosition,
        { passive: true }
    );

    ticketMenuCollectionList.addEventListener(
        "touchcancel",
        resetMenuTouchPosition,
        { passive: true }
    );

    ticketMenuCollectionList.addEventListener(
        "scroll",
        () => {
            closeTicketMenus();
        },
        { passive: true }
    );
}

// =========================
// Ticket Delete Effect
// =========================

document.querySelectorAll(".movie-card__delete-form").forEach((form) => {
    form.addEventListener("submit", (event) => {
        event.preventDefault();

        if (form.dataset.isDeleting === "true") {
            return;
        }

        const card = form.closest(".movie-card");
        const deleteButton = form.querySelector(
            ".movie-card__menu-action--delete"
        );

        if (!card || !deleteButton) {
            form.submit();
            return;
        }

        form.dataset.isDeleting = "true";
        deleteButton.disabled = true;

        const paperPieces = document.createElement("span");
        paperPieces.classList.add("ticket-delete-pieces");
        paperPieces.setAttribute("aria-hidden", "true");

        for (let index = 1; index <= 3; index += 1) {
            const piece = document.createElement("span");

            piece.classList.add(
                "ticket-delete-pieces__piece",
                `ticket-delete-pieces__piece--${index}`
            );

            paperPieces.appendChild(piece);
        }

        card.appendChild(paperPieces);

        window.requestAnimationFrame(() => {
            card.classList.add("is-deleting");
        });

        window.setTimeout(() => {
            form.submit();
        }, 800);
    });
});

document.querySelectorAll(".toast-message").forEach((toast) => {
    window.setTimeout(() => {
        toast.classList.add("toast-message--hide");

        window.setTimeout(() => {
            toast.remove();
        }, 300);
    }, 2200);
});

// =========================
// Movie Candidate Indicator
// =========================

const candidateList = document.querySelector(".movie-candidate-list");

if (candidateList) {

    const cards = candidateList.querySelectorAll(".movie-candidate");

    const dots = document.querySelectorAll(
        ".start-card--candidates .collection-indicator__dot"
    );

    const updateIndicator = () => {

        const listCenter =
            candidateList.scrollLeft + candidateList.clientWidth / 2;

        let activeIndex = 0;
        let shortestDistance = Infinity;

        cards.forEach((card, index) => {

            const cardCenter =
                card.offsetLeft + card.offsetWidth / 2;

            const distance = Math.abs(cardCenter - listCenter);

            if (distance < shortestDistance) {
                shortestDistance = distance;
                activeIndex = index;
            }

        });

        dots.forEach((dot, index) => {
            dot.classList.toggle("is-active", index === activeIndex);
        });

    };

    candidateList.addEventListener("scroll", updateIndicator);

    updateIndicator();

}

// =========================
// Movie Candidate Selection
// =========================

const candidateForms = document.querySelectorAll(
    ".movie-candidate__select"
);

candidateForms.forEach((button) => {
    const form = button.closest("form");

    if (!form) {
        return;
    }

    form.addEventListener("submit", (event) => {
        if (form.dataset.submitting === "true") {
            event.preventDefault();
            return;
        }

        event.preventDefault();

        const card = button.closest(".movie-candidate");

        form.dataset.submitting = "true";
        button.textContent = "ADDING...";
        button.disabled = true;

        if (card) {
            card.classList.add("is-selected");
        }

        window.setTimeout(() => {
            form.submit();
        }, 650);
    });
});

const titleInput = document.getElementById("title");

const autocompleteResults =
    document.getElementById("autocomplete-results") ||
    document.getElementById("watch-autocomplete-results");

let autocompleteController = null;
let autocompleteTimer = null;

const normalizeMovieTitle = (text) => {
    return String(text || "")
        .normalize("NFKC")
        .toLowerCase()
        .replace(/[・･:：\s\-‐‑‒–—―]/g, "");
};

if (titleInput && autocompleteResults) {

    const closeAutocomplete = () => {
        window.clearTimeout(autocompleteTimer);
        autocompleteTimer = null;

        if (autocompleteController) {
            autocompleteController.abort();
            autocompleteController = null;
        }

        autocompleteResults.replaceChildren();
        autocompleteResults.style.display = "none";
        titleInput.setAttribute("aria-expanded", "false");
    };

    const openAutocomplete = () => {
        autocompleteResults.style.display = "block";
        titleInput.setAttribute("aria-expanded", "true");
    };

    const selectAutocompleteMovie = (movie) => {
        titleInput.value = movie.title;
        closeAutocomplete();
        titleInput.focus();
    };

    titleInput.addEventListener("input", () => {

        const keyword = titleInput.value.trim();

        window.clearTimeout(autocompleteTimer);

        if (autocompleteController) {
            autocompleteController.abort();
            autocompleteController = null;
        }

        if (keyword.length < 2) {
            closeAutocomplete();
            return;
        }

        autocompleteTimer = window.setTimeout(async () => {
            autocompleteTimer = null;

            const requestController = new AbortController();
            autocompleteController = requestController;

            try {
                const response = await fetch(
                    `/movies/autocomplete?q=${encodeURIComponent(keyword)}`,
                    {
                        signal: requestController.signal
                    }
                );

                if (!response.ok) {
                    throw new Error("映画候補を取得できませんでした。");
                }

                const movies = await response.json();

                const currentKeyword = titleInput.value.trim();

                if (currentKeyword !== keyword) {
                    return;
                }

                const normalizedKeyword =
                    normalizeMovieTitle(currentKeyword);

                const filteredMovies = movies.filter((movie) => {
                    const title =
                        normalizeMovieTitle(movie.title);

                    const originalTitle =
                        normalizeMovieTitle(movie.original_title);

                    return (
                        title.includes(normalizedKeyword) ||
                        originalTitle.includes(normalizedKeyword)
                    );
                });

                autocompleteResults.replaceChildren();

                filteredMovies.forEach((movie, index) => {

                    const item = document.createElement("button");

                    item.className = "autocomplete-item";
                    item.type = "button";
                    item.id = `movie-suggestion-${index}`;
                    item.setAttribute("role", "option");
                    item.textContent = movie.title;

                    item.addEventListener("click", () => {
                        selectAutocompleteMovie(movie);
                    });

                    item.addEventListener("keydown", (event) => {
                        const items = Array.from(
                            autocompleteResults.querySelectorAll(
                                ".autocomplete-item"
                            )
                        );

                        const itemIndex = items.indexOf(item);

                        if (event.key === "ArrowDown") {
                            event.preventDefault();
                            items[itemIndex + 1]?.focus();
                        }

                        if (event.key === "ArrowUp") {
                            event.preventDefault();

                            if (itemIndex === 0) {
                                titleInput.focus();
                            } else {
                                items[itemIndex - 1]?.focus();
                            }
                        }

                        if (event.key === "Escape") {
                            event.preventDefault();
                            closeAutocomplete();
                            titleInput.focus();
                        }
                    });

                    autocompleteResults.appendChild(item);

                });

                if (filteredMovies.length > 0) {
                    openAutocomplete();
                } else {
                    closeAutocomplete();
                }

            } catch (error) {
                if (error.name === "AbortError") {
                    return;
                }

                console.error(error);

                closeAutocomplete();
            } finally {
                if (autocompleteController === requestController) {
                    autocompleteController = null;
                }
            }

        }, 300);

    });

    titleInput.addEventListener("keydown", (event) => {
        if (event.key === "ArrowDown") {
            const firstItem = autocompleteResults.querySelector(
                ".autocomplete-item"
            );

            if (firstItem) {
                event.preventDefault();
                firstItem.focus();
            }
        }

        if (event.key === "Escape") {
            closeAutocomplete();
        }
    });

    document.addEventListener("pointerdown", (event) => {
        if (
            event.target !== titleInput
            && !autocompleteResults.contains(event.target)
        ) {
            closeAutocomplete();
        }
    });

}

// =========================
// Rewatch Ticket Stack
// =========================

document.querySelectorAll("[data-ticket-stack]").forEach((stack) => {
    const ticketCards = Array.from(
        stack.querySelectorAll("[data-ticket-stack-card]")
    );
    const nextButtons = Array.from(
        stack.querySelectorAll("[data-ticket-stack-next]")
    );
    const positionLabels = Array.from(
        stack.querySelectorAll("[data-ticket-stack-position]")
    );
    const reducedMotion = window.matchMedia(
        "(prefers-reduced-motion: reduce)"
    );

    if (ticketCards.length < 2 || !nextButtons.length) {
        return;
    }

    let activeTicketIndex = 0;
    let isTurningTicket = false;

    const updateTicketPosition = () => {
        positionLabels.forEach((label, index) => {
            label.textContent = `${index + 1} / ${ticketCards.length}`;
        });

        nextButtons.forEach((button, index) => {
            const title = ticketCards[index]
                ?.querySelector(".movie-card")
                ?.dataset.movieTitle;

            button.setAttribute(
                "aria-label",
                title
                    ? `Show another viewing of ${title}`
                    : "Show another viewing"
            );
        });
    };

    const showNextTicket = () => {
        if (isTurningTicket) {
            return;
        }

        isTurningTicket = true;

        const currentTicket = ticketCards[activeTicketIndex];
        const nextTicketIndex = (
            activeTicketIndex + 1
        ) % ticketCards.length;
        const nextTicket = ticketCards[nextTicketIndex];

        const revealNextTicket = () => {
            currentTicket.hidden = true;
            currentTicket.classList.remove(
                "is-active",
                "is-turning"
            );

            activeTicketIndex = nextTicketIndex;
            nextTicket.hidden = false;
            nextTicket.classList.add(
                "is-active",
                "is-revealing"
            );

            updateTicketPosition();

            window.setTimeout(() => {
                nextTicket.classList.remove("is-revealing");
                isTurningTicket = false;
            }, reducedMotion.matches ? 0 : 220);
        };

        if (reducedMotion.matches) {
            revealNextTicket();
            return;
        }

        currentTicket.classList.add("is-turning");
        window.setTimeout(revealNextTicket, 170);
    };

    nextButtons.forEach((button) => {
        button.addEventListener("click", showNextTicket);
    });

    stack.addEventListener("click", (event) => {
        if (
            event.target.closest(
                "a, button, input, textarea, select, form, [role='menu']"
            )
        ) {
            return;
        }

        showNextTicket();
    });

    updateTicketPosition();
});

// =========================
// Collection Indicator
// =========================

const collectionList = document.querySelector(
    ".start-card--collection ul"
);

if (collectionList) {
    const collectionSection = collectionList.closest(
        ".start-card--collection"
    );

    const cards = collectionList.querySelectorAll("li");

    const dots = document.querySelectorAll(
        ".collection-indicator__dot"
    );

    const mobileCollectionQuery = window.matchMedia(
        "(max-width: 767px)"
    );

    const previousPageUrl =
        collectionSection?.dataset.prevUrl || "";

    const nextPageUrl =
        collectionSection?.dataset.nextUrl || "";

    let activeIndex = 0;
    let touchStartX = 0;
    let touchStartY = 0;
    let startedAtFirstCard = false;
    let startedAtLastCard = false;
    let isChangingPage = false;
    let collectionHeightTimer = null;

    const updateCollectionIndicator = () => {
        const listCenter =
            collectionList.scrollLeft
            + collectionList.clientWidth / 2;

        let shortestDistance = Infinity;

        cards.forEach((card, index) => {
            const cardCenter =
                card.offsetLeft + card.offsetWidth / 2;

            const distance = Math.abs(
                cardCenter - listCenter
            );

            if (distance < shortestDistance) {
                shortestDistance = distance;
                activeIndex = index;
            }
        });

        dots.forEach((dot, index) => {
            dot.classList.toggle(
                "is-active",
                index === activeIndex
            );
        });
    };

    const moveToPage = (url, openAtLastCard = false) => {
        if (!url || isChangingPage) {
            return;
        }

        isChangingPage = true;

        const destination = new URL(
            url,
            window.location.origin
        );

        if (openAtLastCard) {
            destination.searchParams.set(
                "edge",
                "last"
            );
        }

        window.location.href = destination.toString();
    };

    collectionList.addEventListener(
        "touchstart",
        (event) => {
            if (
                !mobileCollectionQuery.matches
                || event.touches.length !== 1
            ) {
                return;
            }

            touchStartX = event.touches[0].clientX;
            touchStartY = event.touches[0].clientY;

            startedAtFirstCard = activeIndex === 0;
            startedAtLastCard =
                activeIndex === cards.length - 1;
        },
        { passive: true }
    );

    collectionList.addEventListener(
        "touchend",
        (event) => {
            if (
                !mobileCollectionQuery.matches
                || !event.changedTouches.length
            ) {
                return;
            }

            const touchEndX =
                event.changedTouches[0].clientX;

            const touchEndY =
                event.changedTouches[0].clientY;

            const distanceX = touchEndX - touchStartX;
            const distanceY = touchEndY - touchStartY;

            const isHorizontalSwipe =
                Math.abs(distanceX) >= 50
                && Math.abs(distanceX) > Math.abs(distanceY);

            if (!isHorizontalSwipe) {
                return;
            }

            if (
                startedAtLastCard
                && distanceX < 0
            ) {
                moveToPage(nextPageUrl);
                return;
            }

            if (
                startedAtFirstCard
                && distanceX > 0
            ) {
                moveToPage(previousPageUrl, true);
            }
        },
        { passive: true }
    );

    collectionList.addEventListener(
        "scroll",
        updateCollectionIndicator
    );

    window.addEventListener(
        "resize",
        updateCollectionIndicator
    );

    const openRequestedCard = () => {
        const pageUrl = new URL(
            window.location.href
        );

        if (
            pageUrl.searchParams.get("edge") === "last"
            && cards.length
        ) {
            collectionList.scrollLeft =
                collectionList.scrollWidth
                - collectionList.clientWidth;

            pageUrl.searchParams.delete("edge");

            window.history.replaceState(
                {},
                "",
                pageUrl.toString()
            );
        }

        updateCollectionIndicator();
    };

    window.addEventListener(
        "load",
        openRequestedCard
    );

    openRequestedCard();
}

// =========================
// Wacth_list Indicator
// =========================

// =========================
// Watch List Indicator
// =========================

const watchList = document.querySelector(".watch-list");

if (watchList) {
    const pages = watchList.querySelectorAll(".watch-list__page");

    const indicator = watchList.nextElementSibling;

    const dots = indicator
        ? indicator.querySelectorAll(".collection-indicator__dot")
        : [];

    const updateWatchListIndicator = () => {
        let activeIndex = 0;
        let shortestDistance = Infinity;

        pages.forEach((page, index) => {
            const distance = Math.abs(
                page.offsetLeft - watchList.scrollLeft
            );

            if (distance < shortestDistance) {
                shortestDistance = distance;
                activeIndex = index;
            }
        });

        dots.forEach((dot, index) => {
            dot.classList.toggle(
                "is-active",
                index === activeIndex
            );
        });
    };

    watchList.addEventListener(
        "scroll",
        updateWatchListIndicator,
        { passive: true }
    );

    window.addEventListener(
        "resize",
        updateWatchListIndicator
    );

    updateWatchListIndicator();
}

// =========================
// Achievement Unlocked
// =========================

const collectionPage = document.querySelector(
    ".start-card--collection"
);

const currentUrl = new URL(window.location.href);
const achievementValue = Number(
    currentUrl.searchParams.get("achievement")
);

const achievementNames = {
    10: "FIRST REEL",
    30: "FEATURE PRESENTATION",
    50: "SILVER SCREEN",
    100: "GRAND FINALE",
};

const achievementMilestones = [10, 30, 50, 100];

if (
    collectionPage
    && achievementMilestones.includes(achievementValue)
) {
    const achievementEffect = document.createElement("div");

    achievementEffect.classList.add("achievement-effect");

    const achievementName =
        achievementNames[achievementValue]
        ?? `${achievementValue} TICKETS`;

    achievementEffect.innerHTML = `
        <div class="achievement-effect__burst" aria-hidden="true"></div>

        <div
            class="achievement-effect__card"
            role="status"
            aria-live="polite"
        >
            <span class="achievement-effect__eyebrow">
                ACHIEVEMENT
            </span>

            <strong class="achievement-effect__title">
                UNLOCKED!
            </strong>

            <span class="achievement-effect__name">
                ${achievementName}
            </span>

            <span class="achievement-effect__count">
                ${achievementValue} TICKETS
            </span>
        </div>
    `;

    const burst = achievementEffect.querySelector(
        ".achievement-effect__burst"
    );

    const particleCount = 12;

    for (
        let index = 0;
        index < particleCount;
        index += 1
    ) {
        const particle = document.createElement("span");

        particle.classList.add(
            "achievement-effect__particle",
            `achievement-effect__particle--${index + 1}`
        );

        if (index % 3 === 0) {
            particle.classList.add(
                "achievement-effect__particle--star"
            );
            particle.textContent = "★";
        }

        burst.appendChild(particle);
    }

    document.body.appendChild(achievementEffect);

    currentUrl.searchParams.delete("achievement");

    window.history.replaceState(
        {},
        "",
        `${currentUrl.pathname}${currentUrl.search}${currentUrl.hash}`
    );

    window.setTimeout(() => {
        achievementEffect.classList.add(
            "achievement-effect--hide"
        );
    }, 2200);

    window.setTimeout(() => {
        achievementEffect.remove();
    }, 2600);
}

// =========================
// Special Achievement
// =========================

const specialAchievementValue = currentUrl.searchParams.get(
    "special_achievement"
);

const hasFiveStarClubUnlock =
    specialAchievementValue === "five_star_club";

if (
    collectionPage
    && hasFiveStarClubUnlock
) {
    const trophyLink = collectionPage.querySelector(
        ".achievement-trophy-link"
    );

    currentUrl.searchParams.delete(
        "special_achievement"
    );

    window.history.replaceState(
        {},
        "",
        `${currentUrl.pathname}${currentUrl.search}${currentUrl.hash}`
    );

    if (trophyLink) {
        const showTrophyUnlockEffect = () => {
            const starEffect = document.createElement(
                "span"
            );

            starEffect.classList.add(
                "trophy-unlock-effect"
            );

            starEffect.setAttribute(
                "role",
                "status"
            );

            starEffect.setAttribute(
                "aria-label",
                "FIVE STAR CLUB unlocked"
            );

            for (
                let index = 0;
                index < 6;
                index += 1
            ) {
                const star = document.createElement(
                    "span"
                );

                star.classList.add(
                    "trophy-unlock-effect__star",
                    `trophy-unlock-effect__star--${index + 1}`
                );

                star.textContent = "★";
                star.setAttribute(
                    "aria-hidden",
                    "true"
                );

                starEffect.appendChild(star);
            }

            trophyLink.appendChild(starEffect);

            trophyLink.classList.add(
                "achievement-trophy-link--unlocked"
            );

            window.setTimeout(() => {
                trophyLink.classList.remove(
                    "achievement-trophy-link--unlocked"
                );

                starEffect.remove();
            }, 1500);
        };

        const trophyEffectDelay =
            achievementMilestones.includes(
                achievementValue
            )
                ? 2750
                : 150;

        window.setTimeout(
            showTrophyUnlockEffect,
            trophyEffectDelay
        );
    }
}

// =========================
// Fan Favorite Heart Rain
// =========================

const heartRainRequested =
    currentUrl.searchParams.get("heart_rain") === "1";

if (
    collectionPage
    && heartRainRequested
) {
    currentUrl.searchParams.delete("heart_rain");

    window.history.replaceState(
        {},
        "",
        `${currentUrl.pathname}${currentUrl.search}${currentUrl.hash}`
    );

    const showHeartRain = () => {
        const heartRain = document.createElement("div");

        heartRain.classList.add("fan-favorite-rain");

        heartRain.setAttribute(
            "role",
            "status"
        );

        heartRain.setAttribute(
            "aria-label",
            "FAN FAVORITE unlocked"
        );

        const heartCount = 38;

        for (
            let index = 0;
            index < heartCount;
            index += 1
        ) {
            const heart = document.createElement("span");

            heart.classList.add(
                "fan-favorite-rain__heart"
            );

            heart.textContent =
                index % 4 === 0
                    ? "♡"
                    : "♥";

            heart.setAttribute(
                "aria-hidden",
                "true"
            );

            heart.style.setProperty(
                "--heart-left",
                `${Math.random() * 100}vw`
            );

            heart.style.setProperty(
                "--heart-size",
                `${12 + Math.random() * 16}px`
            );

            heart.style.setProperty(
                "--heart-delay",
                `${Math.random() * 1.4}s`
            );

            heart.style.setProperty(
                "--heart-duration",
                `${2.6 + Math.random() * 1.4}s`
            );

            heart.style.setProperty(
                "--heart-drift",
                `${-45 + Math.random() * 90}px`
            );

            heart.style.setProperty(
                "--heart-rotate",
                `${-160 + Math.random() * 320}deg`
            );

            heartRain.appendChild(heart);
        }

        document.body.appendChild(heartRain);

        window.setTimeout(() => {
            heartRain.remove();
        }, 5200);
    };

    window.setTimeout(
        showHeartRain,
        180
    );
}

// =========================
// Ticket Reprinted
// =========================

const reprintedMovieId = Number(
    currentUrl.searchParams.get("reprinted")
);

if (
    collectionPage
    && Number.isInteger(reprintedMovieId)
    && reprintedMovieId > 0
) {
    const reprintedCard = collectionPage.querySelector(
        `.movie-card[data-movie-id="${reprintedMovieId}"]`
    );

    currentUrl.searchParams.delete("reprinted");

    window.history.replaceState(
        {},
        "",
        `${currentUrl.pathname}${currentUrl.search}${currentUrl.hash}`
    );

    if (reprintedCard) {
        const cardList = reprintedCard.closest("ul");

        if (cardList) {
            const targetLeft =
                reprintedCard.offsetLeft
                - (
                    cardList.clientWidth
                    - reprintedCard.clientWidth
                ) / 2;

            cardList.scrollTo({
                left: targetLeft,
                behavior: prefersReducedMotion
                    ? "auto"
                    : "smooth",
            });
        }

        const showReprintedEffect = () => {
            const reprintedEffect =
                document.createElement("div");

            reprintedEffect.classList.add(
                "reprinted-effect"
            );

            reprintedEffect.setAttribute(
                "role",
                "status"
            );

            reprintedEffect.setAttribute(
                "aria-live",
                "polite"
            );

            reprintedEffect.innerHTML = `
                <div class="reprinted-effect__stamp">
                    <strong>REPRINTED</strong>
                    <span>TICKET UPDATED</span>
                </div>
            `;

            reprintedCard.appendChild(
                reprintedEffect
            );

            reprintedCard.classList.add(
                "movie-card--reprinted"
            );

            window.setTimeout(() => {
                reprintedCard.classList.remove(
                    "movie-card--reprinted"
                );

                reprintedEffect.remove();
            }, 2100);
        };

        let reprintedEffectDelay = 350;

        if (
            achievementMilestones.includes(
                achievementValue
            )
            && hasFiveStarClubUnlock
        ) {
            reprintedEffectDelay = 4500;
        } else if (
            achievementMilestones.includes(
                achievementValue
            )
        ) {
            reprintedEffectDelay = 2750;
        } else if (hasFiveStarClubUnlock) {
            reprintedEffectDelay = 1800;
        }

        window.setTimeout(
            showReprintedEffect,
            reprintedEffectDelay
        );
    }
}

// =========================
// Newly Issued Ticket
// =========================

const issuedMovieId = Number(
    currentUrl.searchParams.get("issued")
);

if (
    collectionPage
    && Number.isInteger(issuedMovieId)
    && issuedMovieId > 0
) {
    const issuedCard = collectionPage.querySelector(
        `.movie-card[data-movie-id="${issuedMovieId}"]`
    );

    currentUrl.searchParams.delete("issued");

    window.history.replaceState(
        {},
        "",
        `${currentUrl.pathname}${currentUrl.search}${currentUrl.hash}`
    );

    if (issuedCard) {
        issuedCard.classList.add(
            "movie-card--newly-issued"
        );

        window.setTimeout(() => {
            issuedCard.classList.remove(
                "movie-card--newly-issued"
            );
        }, 900);
    }
}

// =========================
// Double Feature
// =========================

const doubleFeatureMovieId = Number(
    currentUrl.searchParams.get("double_feature")
);

if (
    collectionPage
    && Number.isInteger(doubleFeatureMovieId)
    && doubleFeatureMovieId > 0
) {
    const doubleFeatureCard = collectionPage.querySelector(
        `.movie-card[data-movie-id="${doubleFeatureMovieId}"]`
    );

    currentUrl.searchParams.delete("double_feature");

    window.history.replaceState(
        {},
        "",
        `${currentUrl.pathname}${currentUrl.search}${currentUrl.hash}`
    );

    if (doubleFeatureCard) {
        const showDoubleFeatureEffect = () => {
            const doubleFeatureEffect =
                document.createElement("div");

            doubleFeatureEffect.classList.add(
                "double-feature-effect"
            );

            doubleFeatureEffect.setAttribute(
                "role",
                "status"
            );

            doubleFeatureEffect.setAttribute(
                "aria-live",
                "polite"
            );

            doubleFeatureEffect.innerHTML = `
                <span
                    class="double-feature-effect__star double-feature-effect__star--left"
                    aria-hidden="true"
                >
                    ★
                </span>

                <div class="double-feature-effect__stamp">
                    <strong>DOUBLE FEATURE</strong>
                    <span>2ND WATCH</span>
                </div>

                <span
                    class="double-feature-effect__star double-feature-effect__star--right"
                    aria-hidden="true"
                >
                    ★
                </span>
            `;

            doubleFeatureCard.appendChild(
                doubleFeatureEffect
            );

            window.setTimeout(() => {
                doubleFeatureEffect.remove();
            }, 2100);
        };

        let effectDelay = 150;

       if (
           achievementMilestones.includes(achievementValue)
           && hasFiveStarClubUnlock
       ) {
           effectDelay = 4500;
       } else if (
           achievementMilestones.includes(achievementValue)
       ) {
           effectDelay = 2700;
       } else if (hasFiveStarClubUnlock) {
           effectDelay = 1850;
       }

        window.setTimeout(
            showDoubleFeatureEffect,
            effectDelay
        );
    }
}

const aboutLink = document.querySelector("[data-about-transition]");
const pageTransition = document.querySelector(
    ".page-transition"
);

const aboutPage = document.querySelector(
    ".start-card--about"
);

const navigateWithFade = (url, delay = 350) => {
    if (!pageTransition) {
        window.location.href = url;
        return;
    }

    pageTransition.classList.add("is-active");

    window.setTimeout(() => {
        window.location.href = url;
    }, delay);
};

// 他ページからAboutへ入る
if (!aboutPage) {
    const aboutLink = document.querySelector(
        "[data-about-transition]"
    );

    if (aboutLink) {
        aboutLink.addEventListener("click", (event) => {
            event.preventDefault();

            navigateWithFade(
                aboutLink.href,
                600
            );
        });
    }
}

// =========================
// PWA Launch
// =========================

(() => {
    const launchScreen = document.querySelector(
        "[data-app-launch]"
    );

    if (!launchScreen) {
        return;
    }

    const prefersReducedMotion = window.matchMedia(
        "(prefers-reduced-motion: reduce)"
    ).matches;

    if (prefersReducedMotion) {
        launchScreen.remove();
        return;
    }

    const launchParams = new URLSearchParams(
        window.location.search
    );

    const isLaunchPreview =
        launchParams.get("launch_preview") === "1";

    const isStandaloneApp =
        window.matchMedia("(display-mode: standalone)").matches
        || window.navigator.standalone === true;

    let hasPlayedInThisSession = false;

    try {
        hasPlayedInThisSession =
            window.sessionStorage.getItem(
                "cinemaStubLaunchPlayed"
            ) === "true";
    } catch {
        hasPlayedInThisSession = false;
    }

    const shouldPlayLaunch =
        isLaunchPreview
        || (
            isStandaloneApp
            && !hasPlayedInThisSession
        );

    if (!shouldPlayLaunch) {
        launchScreen.remove();
        return;
    }

    if (isStandaloneApp) {
        try {
            window.sessionStorage.setItem(
                "cinemaStubLaunchPlayed",
                "true"
            );
        } catch {
            // sessionStorageが使えない場合も演出は続ける
        }
    }

    launchScreen.hidden = false;

    window.requestAnimationFrame(() => {
        window.requestAnimationFrame(() => {
            launchScreen.classList.add("is-playing");
        });
    });

    window.setTimeout(() => {
        launchScreen.classList.add("is-leaving");
    }, 2250);

    window.setTimeout(() => {
        launchScreen.remove();
    }, 2550);
})();

// =========================
// On This Day Memory
// =========================

const anniversaryMemory = document.querySelector(
    "[data-anniversary-memory]"
);

if (anniversaryMemory) {
    const anniversaryClose = anniversaryMemory.querySelector(
        ".anniversary-memory__close"
    );

    anniversaryClose?.addEventListener("click", () => {
        anniversaryMemory.classList.add(
            "anniversary-memory--closing"
        );

        window.setTimeout(() => {
            anniversaryMemory.remove();
        }, 350);
    });
}

// =========================
// Projector Logo Easter Egg
// =========================

const projectorLogos = document.querySelectorAll(
    ".start-card > .cinema-logo .cinema-logo__projector"
);

projectorLogos.forEach((projector) => {
    const logo = projector.closest(".cinema-logo");

    if (!logo) {
        return;
    }

    projector.removeAttribute("aria-hidden");
    projector.setAttribute("role", "button");
    projector.setAttribute("tabindex", "0");
    projector.setAttribute(
        "aria-label",
        "Play projector animation"
    );

    let animationTimer = null;

    const playProjector = () => {
        window.clearTimeout(animationTimer);

        logo.classList.remove(
            "cinema-logo--projector-playing"
        );

        void logo.offsetWidth;

        logo.classList.add(
            "cinema-logo--projector-playing"
        );

        animationTimer = window.setTimeout(() => {
            logo.classList.remove(
                "cinema-logo--projector-playing"
            );
        }, 1100);
    };

    projector.addEventListener(
        "click",
        playProjector
    );

    projector.addEventListener("keydown", (event) => {
        if (
            event.key !== "Enter"
            && event.key !== " "
        ) {
            return;
        }

        event.preventDefault();
        playProjector();
    });
});

// =========================
// Achievement Stamp Replay
// =========================

const replayableStamps = document.querySelectorAll(
    "[data-stamp-replay]"
);

replayableStamps.forEach((stamp) => {
    stamp.addEventListener("click", () => {
        stamp.classList.remove("is-replaying");

        void stamp.offsetWidth;

        stamp.classList.add("is-replaying");
    });
});

// =========================
// Year's Best Ranking
// =========================

const yearBest = document.querySelector("[data-year-best]");

if (yearBest) {
    const form = yearBest.querySelector("[data-year-best-form]");
    const list = yearBest.querySelector("[data-year-best-list]");
    const select = yearBest.querySelector("[data-year-best-select]");
    const addButton = yearBest.querySelector("[data-year-best-add]");
    const count = yearBest.querySelector("[data-year-best-count]");
    const template = yearBest.querySelector("[data-year-best-template]");
    const saveButton = yearBest.querySelector("[data-year-best-save]");
    const limit = Number(yearBest.dataset.yearBestLimit) || 5;

    const getItems = () => Array.from(
        list?.querySelectorAll("[data-year-best-item]") || []
    );

    const announceRanking = (message) => {
        const announcer = document.querySelector(
            "#app-status-announcer"
        );

        if (!announcer) {
            return;
        }

        announcer.textContent = "";

        window.requestAnimationFrame(() => {
            announcer.textContent = message;
        });
    };

    const updateRanking = () => {
        const items = getItems();

        items.forEach((item, index) => {
            const rank = item.querySelector("[data-year-best-rank]");
            const upButton = item.querySelector("[data-year-best-up]");
            const downButton = item.querySelector("[data-year-best-down]");
            const removeButton = item.querySelector(
                "[data-year-best-remove]"
            );
            const title = item.querySelector("h3")?.textContent.trim()
                || "film";

            if (rank) {
                rank.textContent = String(index + 1);
            }

            if (upButton) {
                upButton.disabled = index === 0;
                upButton.setAttribute(
                    "aria-label",
                    `Move ${title} up`
                );
            }

            if (downButton) {
                downButton.disabled = index === items.length - 1;
                downButton.setAttribute(
                    "aria-label",
                    `Move ${title} down`
                );
            }

            removeButton?.setAttribute(
                "aria-label",
                `Remove ${title}`
            );
        });

        if (count) {
            count.textContent = String(items.length);
        }

        if (select) {
            select.disabled = items.length >= limit;
        }

        if (addButton) {
            addButton.disabled = (
                items.length >= limit
                || !select?.value
            );
        }
    };

    select?.addEventListener("change", updateRanking);

    addButton?.addEventListener("click", () => {
        if (!list || !select || !template || getItems().length >= limit) {
            return;
        }

        const option = select.selectedOptions[0];

        if (!option?.value) {
            return;
        }

        const item = template.content.firstElementChild.cloneNode(true);
        const hiddenInput = item.querySelector("input[name='movie_ids']");
        const poster = item.querySelector("img");
        const posterPlaceholder = item.querySelector(
            ".year-best-card__poster span"
        );
        const title = option.dataset.title || option.textContent.trim();
        const watchedOn = option.dataset.watchDate || "";
        const posterPath = option.dataset.posterPath || "";

        item.dataset.movieId = option.value;

        if (hiddenInput) {
            hiddenInput.value = option.value;
        }

        const titleElement = item.querySelector("h3");
        const dateElement = item.querySelector("p");

        if (titleElement) {
            titleElement.textContent = title;
        }

        if (dateElement) {
            dateElement.textContent = `WATCHED ${watchedOn}`;
        }

        if (poster && posterPath) {
            poster.src = `https://image.tmdb.org/t/p/w185${posterPath}`;
            poster.hidden = false;
            posterPlaceholder?.setAttribute("hidden", "");
        }

        option.disabled = true;
        select.value = "";
        list.appendChild(item);
        updateRanking();
        announceRanking(`${title} added to year's best.`);
    });

    list?.addEventListener("click", (event) => {
        const button = event.target.closest("button");
        const item = event.target.closest("[data-year-best-item]");

        if (!button || !item) {
            return;
        }

        const title = item.querySelector("h3")?.textContent.trim()
            || "Film";

        if (button.matches("[data-year-best-up]")) {
            const previousItem = item.previousElementSibling;

            if (previousItem) {
                list.insertBefore(item, previousItem);
                announceRanking(`${title} moved up.`);
            }
        } else if (button.matches("[data-year-best-down]")) {
            const nextItem = item.nextElementSibling;

            if (nextItem) {
                list.insertBefore(nextItem, item);
                announceRanking(`${title} moved down.`);
            }
        } else if (button.matches("[data-year-best-remove]")) {
            const option = Array.from(select?.options || []).find(
                (candidate) => candidate.value === item.dataset.movieId
            );

            if (option) {
                option.disabled = false;
            }

            item.remove();
            announceRanking(`${title} removed from year's best.`);
        }

        updateRanking();
    });

    form?.addEventListener("submit", (event) => {
        if (!saveButton || form.dataset.submitting === "true") {
            event.preventDefault();
            return;
        }

        form.dataset.submitting = "true";
        saveButton.disabled = true;
        saveButton.setAttribute("aria-busy", "true");
        saveButton.textContent = "SAVING...";
    });

    updateRanking();
}

// =========================
// Stats Film Data Sync
// =========================

const statsSyncForms = document.querySelectorAll(
    "[data-stats-sync-form]"
);

statsSyncForms.forEach((form) => {
    form.addEventListener("submit", (event) => {
        const button = form.querySelector(
            "[data-stats-sync-button]"
        );

        if (!button) {
            return;
        }

        if (button.disabled) {
            event.preventDefault();
            return;
        }

        button.disabled = true;
        button.setAttribute("aria-busy", "true");
        button.textContent = "SYNCING...";
    });
});
