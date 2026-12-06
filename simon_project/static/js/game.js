const playersDiv = document.getElementById("players");
const info = document.getElementById("info");
const alert = document.getElementById("alert");
const board = document.getElementById("board");
const homeLink = document.getElementById("home-link");
const playAgainForm = document.getElementById("play-again-form");
const leaveForm = document.getElementById("leave-form");
const loading = document.getElementById("loading");
const colorButtons = document.querySelectorAll(".simon");
const sequenceLength = document.getElementById("sequence-length");

const audioContext = new AudioContext();
const notes = {
    red: 524,
    blue: 660,
    yellow: 784,
    green: 1046,
};

const timerContainer = document.getElementById("timer-container");
const timerText = document.getElementById("timer-text");
const timerBar = document.getElementById("timer-bar");

let timerInterval = null;
let loadingTimeout = null;

setTimeout(function () {
    loading.classList.add("d-none");
}, 3000);

const socket = new WebSocket("ws://" + location.host + "/ws/simon/" + code + "/");

socket.onmessage = function (event) {
    const data = JSON.parse(event.data);

    if (data.type === "state") {
        displayState(data);
    }
    if (data.type === "color_played") {
        lightsOn(data.color);
        if (data.wrong) {
            alert.textContent = data.player + " made a mistake (" + data.color + ") and is eliminated !";
        } else {
            alert.textContent = data.player + " played " + data.color;
        }
    }
    if (data.type === "turn_timeout") {
        alert.textContent = data.player + " ran out of time and is eliminated !";
    }
    if (data.type === "error") {
        alert.textContent = data.message;
    }

    if (data.type === "new_game") {
        window.location.href = "/lobby/" + data.code + "/";
    }
};

colorButtons.forEach(function (bouton) {
    bouton.addEventListener("click", function () {
        socket.send(JSON.stringify({ type: "color", color: bouton.dataset.color }));
    });
});

// getting rid of the "loading" if we reload the page during game
function syncLoading(startsInMs) {
    clearTimeout(loadingTimeout);
    if (!startsInMs || startsInMs <= 0) {
        loading.classList.add("d-none");
        return;
    }
    loading.classList.remove("d-none");
    loadingTimeout = setTimeout(function () {
        loading.classList.add("d-none");
    }, startsInMs);
}

// no drift: local countdown based on browser clock
function syncTimer(remainingMs, durationSec, startsInMs) {
    clearInterval(timerInterval);
    if (remainingMs == null || remainingMs === undefined || !durationSec) {
        timerContainer.classList.add("d-none");
        return;
    }

    timerContainer.classList.remove("d-none");
    const durationMs = durationSec * 1000;
    const startAt = performance.now() + (startsInMs || 0);
    const endAt = startAt + remainingMs;

    function render() {
        const now = performance.now();
        // freezing display during intro screen
        const leftMs = now < startAt ? remainingMs : Math.max(0, endAt - now);
        const ratio = Math.min(1, leftMs / durationMs);

        timerText.textContent = (leftMs / 1000).toFixed(1) + "s";
        timerBar.style.width = (ratio * 100) + "%";

        timerBar.classList.remove("bg-success", "bg-warning", "bg-danger");
        if (leftMs <= 5000) {
            timerBar.classList.add("bg-danger");
        } else if (ratio <= 0.5) {
            timerBar.classList.add("bg-warning");
        } else {
            timerBar.classList.add("bg-success");
        }

        if (leftMs === 0) {
            clearInterval(timerInterval);
        }
    }

    render();
    timerInterval = setInterval(render, 100);
}

function displayState(data) {
    playersDiv.innerHTML = "";
    data.players.forEach(function (p) {
        const card = document.createElement("div");
        card.className = "full slot";
        if (p.eliminated) card.classList.add("eliminated");
        if (p.name === data.current && !data.winner) card.classList.add("active");
        const name = document.createElement("div");
        name.textContent = p.name;

        const stats = document.createElement("small");
        stats.textContent = p.turns + " turn(s) · best " + p.best;

        card.appendChild(name);
        card.appendChild(stats);
        playersDiv.appendChild(card);
    });

    sequenceLength.textContent = "Sequence: " + data.length + " color(s)";
    const myPlayer = data.players.find(function (p) { return p.name === me; });

    board.classList.add("inactive");

    if (data.winner) {
        homeLink.classList.remove("d-none");
        leaveForm.classList.add("d-none");

        if (data.winner === me) {
            info.textContent = "You won!";
            playAgainForm.classList.remove("d-none");
        } else {
            info.textContent = data.winner + " won! Wait for them to start a new game, or go back to homepage.";
        }
    } else if (myPlayer && myPlayer.eliminated) {
        info.textContent = "You are eliminated, you are watching the rest of the game.";
    } else if (data.current === me) {
        board.classList.remove("inactive");
        if (data.step > 0) {
            info.textContent = "It's your turn! (" + data.step + "/" + data.length + " color(s) reproduced)";
        } else {
            info.textContent = "It's your turn to play! (" + data.length + " color(s) to reproduce)";
        }
    } else {
        info.textContent = "It's " + data.current + "'s turn to play.";
    }

    syncLoading(data.starts_in_ms)
    syncTimer(data.winner ? null : data.remaining_ms, data.turn_duration, data.starts_in_ms);
}

window.addEventListener("pointerdown", function unlockAudio() {
    if (audioContext.state === "suspended") {
        audioContext.resume();
    }
}, { once: true });

function playTone(color) {
    const frequency = notes[color];
    if (!frequency || audioContext.state !== "running") return;

    const oscillator = audioContext.createOscillator();
    const volume = audioContext.createGain();

    oscillator.frequency.value = frequency;
    volume.gain.setValueAtTime(0.15, audioContext.currentTime);
    volume.gain.exponentialRampToValueAtTime(0.001, audioContext.currentTime + 0.18);

    oscillator.connect(volume);
    volume.connect(audioContext.destination);
    oscillator.start(audioContext.currentTime);
    oscillator.stop(audioContext.currentTime + 0.18);
}

function lightsOn(color) {
    const bouton = document.querySelector(".simon." + color);
    playTone(color);
    bouton.classList.add("lights_on");
    setTimeout(function () {
        bouton.classList.remove("lights_on");
    }, 300);
}
