"use strict";

for (const form of document.querySelectorAll("[data-camera]")) {
    const stage = form.querySelector("[data-stage]");
    const status = form.querySelector("[data-camera-status]");
    const video = form.querySelector("[data-video]");
    const canvas = form.querySelector("[data-canvas]");
    const photo = form.querySelector("[data-photo]");
    const controls = form.querySelector("[data-camera-controls]");
    const start = form.querySelector("[data-start]");
    const snapshot = form.querySelector("[data-snapshot]");
    const stop = form.querySelector("[data-stop]");
    let stream = null;
    let generation = 0;

    function announce(message) {
        status.textContent = message;
        status.hidden = !message;
    }

    function closeCamera() {
        generation += 1;
        if (stream) stream.getTracks().forEach((track) => track.stop());
        stream = null;
        video.srcObject = null;
        stage.hidden = true;
        stop.hidden = true;
        snapshot.disabled = true;
        start.disabled = false;
    }

    if (!navigator.mediaDevices?.getUserMedia || typeof DataTransfer !== "function") {
        announce("Camera snapshots are not available in this browser. You can still choose a photo file directly.");
        continue;
    }
    controls.hidden = false;

    start.addEventListener("click", async () => {
        start.disabled = true;
        const attempt = ++generation;
        try {
            const feed = await navigator.mediaDevices.getUserMedia({
                audio: false, video: { facingMode: "user", width: { ideal: 640 }, height: { ideal: 480 } }
            });
            if (generation !== attempt) {
                feed.getTracks().forEach((track) => track.stop());
                return;
            }
            stream = feed;
            video.srcObject = stream;
            stage.hidden = false;
            stop.hidden = false;
            await video.play();
            if (generation !== attempt) return;
            snapshot.disabled = false;
            announce("Camera on. Center your own face, then choose Use snapshot.");
        } catch {
            closeCamera();
            announce("Could not start a camera. Check browser permissions or choose a photo.");
        }
    });

    stop.addEventListener("click", () => {
        closeCamera();
        announce("Camera stopped.");
    });

    snapshot.addEventListener("click", () => {
        if (!stream || video.videoWidth === 0 || video.videoHeight === 0) return;
        const scale = Math.min(1, 700 / Math.max(video.videoWidth, video.videoHeight));
        canvas.width = Math.round(video.videoWidth * scale);
        canvas.height = Math.round(video.videoHeight * scale);
        canvas.getContext("2d").drawImage(video, 0, 0, canvas.width, canvas.height);
        const capture = generation;
        canvas.toBlob((blob) => {
            canvas.width = canvas.height = 0;
            if (capture !== generation) return;
            closeCamera();
            if (!blob) {
                announce("The picture was not captured. Please try again or choose a photo.");
                return;
            }
            try {
                const files = new DataTransfer();
                files.items.add(new File([blob], "snapshot.jpg", { type: "image/jpeg" }));
                photo.files = files.files;
                announce("Snapshot attached and camera stopped. Submit the form when ready.");
            } catch {
                announce("The browser could not attach the snapshot. Please choose a photo directly.");
            }
        }, "image/jpeg", 0.87);
    });

    document.addEventListener("visibilitychange", () => {
        if (document.hidden && stream) {
            closeCamera();
            announce("Camera stopped when you left the tab.");
        }
    });
    window.addEventListener("pagehide", closeCamera);
    form.addEventListener("submit", closeCamera);
}
