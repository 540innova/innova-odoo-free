/** @odoo-module **/

import { Component, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";

const tourState = {
    active: false,
    recording: false,
    paused: false,
    uploading: false,
    captureEngine: "none",
    captureMode: "app_only",
    projectId: false,
    projectName: "",
    autoDownloadLocal: false,
    enableSubtitles: true,
    settings: {
        fps: 30,
        videoCodec: "auto",
        videoBitrate: 4500000,
        audioSource: "tts_only",
        audioSampleRate: "auto",
        audioBitrate: 192000,
        audioGain: 0.85,
        echoCancellation: true,
    },
    scenes: [],
    currentIndex: 0,
    statusText: "",
    subtitleText: "",
    audioEl: null,
    audioCtx: null,
    audioDest: null,
    gainNode: null,
    compressorNode: null,
    displayStream: null,
    canvasLoopId: null,
    timer: null,
    mediaRecorder: null,
    recordedChunks: [],
    activeMimeType: "video/webm",
    orm: null,
    action: null,
    notification: null,
};

function clearHighlightedElements() {
    document.querySelectorAll("[data-innova-tour-hl='1']").forEach((el) => {
        el.style.outline = "";
        el.style.boxShadow = "";
        el.removeAttribute("data-innova-tour-hl");
    });
}

/**
 * Negocia el mejor códec compatible con Chrome, Edge, Firefox y Safari.
 */
function resolveBestMimeType(preference) {
    if (typeof MediaRecorder === "undefined" || !MediaRecorder.isTypeSupported) {
        return "video/webm";
    }
    const candidatesByPref = {
        mp4_h264: [
            "video/mp4;codecs=avc1.42E01E,mp4a.40.2",
            "video/mp4;codecs=h264,aac",
            "video/mp4",
            "video/webm;codecs=vp9,opus",
            "video/webm",
        ],
        vp9: [
            "video/webm;codecs=vp9,opus",
            "video/webm;codecs=vp8,opus",
            "video/webm",
        ],
        vp8: [
            "video/webm;codecs=vp8,opus",
            "video/webm",
        ],
        auto: [
            "video/webm;codecs=vp9,opus",
            "video/webm;codecs=vp8,opus",
            "video/mp4;codecs=avc1.42E01E,mp4a.40.2",
            "video/mp4",
            "video/webm",
        ],
    };
    const list = candidatesByPref[preference] || candidatesByPref.auto;
    for (const mime of list) {
        if (MediaRecorder.isTypeSupported(mime)) {
            return mime;
        }
    }
    return "video/webm";
}

function stopAndUploadRecording() {
    return new Promise((resolve) => {
        if (tourState.canvasLoopId) {
            clearInterval(tourState.canvasLoopId);
            tourState.canvasLoopId = null;
        }
        if (!tourState.mediaRecorder || tourState.mediaRecorder.state === "inactive") {
            tourState.recording = false;
            resolve(false);
            return;
        }
        tourState.mediaRecorder.onstop = async () => {
            if (tourState.displayStream) {
                tourState.displayStream.getTracks().forEach((t) => t.stop());
                tourState.displayStream = null;
            }
            tourState.recording = false;
            if (!tourState.recordedChunks.length || !tourState.orm || !tourState.projectId) {
                resolve(false);
                return;
            }
            tourState.uploading = true;
            tourState.statusText = "Guardando video en Odoo y preparando reproductor...";
            try {
                const isMp4 = (tourState.activeMimeType || "").includes("mp4");
                const ext = isMp4 ? "mp4" : "webm";
                const blob = new Blob(tourState.recordedChunks, { type: tourState.activeMimeType || "video/webm" });

                if (tourState.autoDownloadLocal) {
                    const dlUrl = URL.createObjectURL(blob);
                    const a = document.createElement("a");
                    a.href = dlUrl;
                    a.download = `Tour_540_Innova_${Date.now()}.${ext}`;
                    document.body.appendChild(a);
                    a.click();
                    a.remove();
                }

                const formData = new FormData();
                formData.append("video", blob, `tour_${tourState.projectId}.${ext}`);
                const resp = await fetch(`/innova_tour_video/upload/${tourState.projectId}`, {
                    method: "POST",
                    body: formData,
                });
                const res = await resp.json();
                if (tourState.notification && res && res.ok) {
                    tourState.notification.add(
                        `Video guardado sin eco (${res.filename}).`,
                        { type: "success" }
                    );
                }
            } catch (err) {
                if (tourState.notification) {
                    tourState.notification.add(`Error al subir video: ${err.message || err}`, { type: "danger" });
                }
            } finally {
                tourState.uploading = false;
                tourState.recordedChunks = [];
                resolve(true);
            }
        };
        tourState.mediaRecorder.stop();
    });
}

async function returnToProjectForm(pid) {
    clearHighlightedElements();
    tourState.active = false;
    tourState.paused = false;
    if (document.fullscreenElement) {
        try { await document.exitFullscreen(); } catch (_e) {}
    }
    if (tourState.audioCtx) {
        try { await tourState.audioCtx.close(); } catch (_e) {}
        tourState.audioCtx = null;
        tourState.audioDest = null;
        tourState.gainNode = null;
        tourState.compressorNode = null;
    }
    if (tourState.action && pid) {
        await tourState.action.doAction(
            {
                type: "ir.actions.act_window",
                res_model: "innova.tour.video.project",
                res_id: pid,
                views: [[false, "form"]],
                target: "current",
            },
            { clearBreadcrumbs: true }
        );
    }
}

/**
 * Construye la cadena WebAudio anti-eco y anti-saturación:
 * - Si audioSource == 'tts_only': NO captura audio del sistema de Windows (evita el eco doble)
 *   y enruta el MP3 TTS una sola vez a audioDest (grabación) y destination (altavoz).
 */
function buildCleanAudioPipeline(displayStream) {
    const mode = tourState.settings.audioSource || "tts_only";
    if (mode === "mute") {
        return [];
    }
    const tracks = [];
    try {
        const AudioContextCls = window.AudioContext || window.webkitAudioContext;
        if (AudioContextCls) {
            const ctxOpts = {};
            if (tourState.settings.audioSampleRate !== "auto") {
                ctxOpts.sampleRate = parseInt(tourState.settings.audioSampleRate, 10) || 48000;
            }
            const ctx = new AudioContextCls(ctxOpts);
            if (ctx.state === "suspended") {
                ctx.resume().catch(() => {});
            }
            const dest = ctx.createMediaStreamDestination();
            const gain = ctx.createGain();
            gain.gain.value = Math.max(0.2, Math.min(1.5, Number(tourState.settings.audioGain || 0.85)));

            if (tourState.settings.echoCancellation) {
                const comp = ctx.createDynamicsCompressor();
                comp.threshold.value = -18;
                comp.knee.value = 12;
                comp.ratio.value = 4;
                comp.attack.value = 0.005;
                comp.release.value = 0.15;
                gain.connect(comp);
                comp.connect(dest);
                comp.connect(ctx.destination);
                tourState.compressorNode = comp;
            } else {
                gain.connect(dest);
                gain.connect(ctx.destination);
            }

            // Solo mezclar audio del sistema si explícitamente se pidió 'system_and_tts'
            if (mode === "system_and_tts" && displayStream && displayStream.getAudioTracks().length) {
                const sysGain = ctx.createGain();
                sysGain.gain.value = 0.5;
                const sysSrc = ctx.createMediaStreamSource(displayStream);
                sysSrc.connect(sysGain);
                sysGain.connect(dest);
            }

            tourState.audioCtx = ctx;
            tourState.audioDest = dest;
            tourState.gainNode = gain;
            tracks.push(...dest.stream.getAudioTracks());
        }
    } catch (_e) {
        if (mode === "system_and_tts" && displayStream && displayStream.getAudioTracks().length) {
            tracks.push(...displayStream.getAudioTracks());
        }
    }
    return tracks;
}

async function runNextTourStep(index) {
    if (!tourState.active || tourState.paused) return;

    if (index >= tourState.scenes.length) {
        tourState.statusText = "Recorrido completado";
        tourState.subtitleText = "Cargando video en el reproductor...";
        if (tourState.audioEl) {
            tourState.audioEl.pause();
            tourState.audioEl = null;
        }
        const pid = tourState.projectId;
        await stopAndUploadRecording();
        await returnToProjectForm(pid);
        return;
    }

    clearHighlightedElements();
    const scene = tourState.scenes[index];
    tourState.currentIndex = index;
    tourState.statusText = `Escena ${index + 1} / ${tourState.scenes.length}: ${scene.name}`;
    tourState.subtitleText = tourState.enableSubtitles ? (scene.narration_text || "") : "";

    if (scene.res_model && tourState.action) {
        try {
            if (scene.res_id && scene.view_mode !== "list") {
                await tourState.action.doAction(
                    {
                        type: "ir.actions.act_window",
                        res_model: scene.res_model,
                        res_id: scene.res_id,
                        views: [[false, "form"]],
                        target: "current",
                    },
                    { clearBreadcrumbs: false }
                );
            } else {
                await tourState.action.doAction(
                    {
                        type: "ir.actions.act_window",
                        res_model: scene.res_model,
                        views: [[false, "list"], [false, "form"]],
                        target: "current",
                    },
                    { clearBreadcrumbs: false }
                );
            }
        } catch (_e) {}
    }

    setTimeout(() => {
        if (!tourState.active || tourState.paused) return;
        if (scene.highlight_selector) {
            try {
                const cleanSel = scene.highlight_selector.split(",").map((p) => p.trim()).filter((p) => !p.includes(":has-text")).join(", ");
                const el = cleanSel ? document.querySelector(cleanSel) : null;
                if (el) {
                    el.scrollIntoView({ behavior: "smooth", block: "center" });
                    el.setAttribute("data-innova-tour-hl", "1");
                    el.style.outline = "4px solid #22c55e";
                    el.style.boxShadow = "0 0 22px rgba(34,197,94,0.85)";
                }
            } catch (_e) {}
        }
    }, 1000);

    if (scene.audio_url && tourState.settings.audioSource !== "mute") {
        try {
            if (tourState.audioEl) {
                tourState.audioEl.pause();
                tourState.audioEl.src = "";
            }
            const audio = new Audio(scene.audio_url);
            audio.crossOrigin = "anonymous";
            if (tourState.audioCtx && tourState.gainNode) {
                if (tourState.audioCtx.state === "suspended") {
                    tourState.audioCtx.resume().catch(() => {});
                }
                const srcNode = tourState.audioCtx.createMediaElementSource(audio);
                // Conectar SOLO a gainNode (que ya va a audioDest y ctx.destination) -> CERO ECO
                srcNode.connect(tourState.gainNode);
            }
            tourState.audioEl = audio;
            audio.play().catch(() => {});
        } catch (_e) {}
    }

    const waitMs = Math.max(4000, Math.round((scene.duration_sec || 7.0) * 1000));
    tourState.timer = setTimeout(() => runNextTourStep(index + 1), waitMs);
}

function startHttpAppCanvasRecording() {
    try {
        const canvas = document.createElement("canvas");
        canvas.width = 1280;
        canvas.height = 720;
        const ctx = canvas.getContext("2d");

        const renderFrame = () => {
            if (!tourState.active) return;
            ctx.fillStyle = "#0f172a";
            ctx.fillRect(0, 0, canvas.width, canvas.height);

            ctx.fillStyle = "#1e293b";
            ctx.fillRect(0, 0, canvas.width, 54);
            ctx.fillStyle = "#38bdf8";
            ctx.font = "bold 20px sans-serif";
            ctx.fillText("540 INNOVA PRO ENTERPRISE · ODOO ERP", 28, 34);

            ctx.fillStyle = "#94a3b8";
            ctx.font = "15px sans-serif";
            ctx.fillText(tourState.projectName || "Tour en Vivo", canvas.width - 360, 33);

            ctx.fillStyle = "#ffffff";
            ctx.beginPath();
            ctx.roundRect(40, 80, canvas.width - 80, 470, 14);
            ctx.fill();

            const sc = tourState.scenes[tourState.currentIndex] || {};
            ctx.fillStyle = "#0284c7";
            ctx.font = "bold 26px sans-serif";
            ctx.fillText(sc.name || tourState.statusText, 72, 132);

            const sheetEl = document.querySelector(".o_form_sheet, .o_list_view, .o_kanban_view");
            ctx.fillStyle = "#334155";
            ctx.font = "17px sans-serif";
            if (sheetEl) {
                const rawLines = (sheetEl.innerText || "")
                    .split("\n")
                    .map((l) => l.trim())
                    .filter((l) => l.length > 1)
                    .slice(0, 12);
                rawLines.forEach((line, i) => {
                    ctx.fillText(line.slice(0, 95), 72, 178 + i * 28);
                });
            }

            if (tourState.subtitleText) {
                ctx.fillStyle = "rgba(15, 23, 42, 0.94)";
                ctx.beginPath();
                ctx.roundRect(60, 575, canvas.width - 120, 110, 12);
                ctx.fill();
                ctx.strokeStyle = "#38bdf8";
                ctx.lineWidth = 2;
                ctx.stroke();

                ctx.fillStyle = "#f8fafc";
                ctx.font = "bold 20px sans-serif";
                const words = tourState.subtitleText.split(" ");
                let line1 = "";
                let line2 = "";
                for (const w of words) {
                    if ((line1 + " " + w).trim().length <= 82 && !line2) {
                        line1 = (line1 + " " + w).trim();
                    } else if ((line2 + " " + w).trim().length <= 82) {
                        line2 = (line2 + " " + w).trim();
                    }
                }
                ctx.fillText(line1, 88, 622);
                if (line2) ctx.fillText(line2, 88, 656);
            }
        };
        renderFrame();
        tourState.canvasLoopId = setInterval(renderFrame, 80);

        const fps = Math.min(30, Math.max(12, tourState.settings.fps || 24));
        const videoStream = canvas.captureStream(fps);
        const audioTracks = buildCleanAudioPipeline(null);
        const combined = new MediaStream([...videoStream.getVideoTracks(), ...audioTracks]);
        const mime = resolveBestMimeType(tourState.settings.videoCodec);
        tourState.activeMimeType = mime;

        tourState.recordedChunks = [];
        const recorder = new MediaRecorder(combined, {
            mimeType: mime,
            audioBitsPerSecond: tourState.settings.audioBitrate,
            videoBitsPerSecond: tourState.settings.videoBitrate,
        });
        recorder.ondataavailable = (ev) => {
            if (ev.data && ev.data.size > 0) tourState.recordedChunks.push(ev.data);
        };
        recorder.start(500);
        tourState.mediaRecorder = recorder;
        tourState.recording = true;
        tourState.captureEngine = "http_canvas";
        return true;
    } catch (_e) {
        return false;
    }
}

async function startBrowserScreenCapture(captureMode) {
    if (!window.isSecureContext || !navigator.mediaDevices || !navigator.mediaDevices.getDisplayMedia) {
        return startHttpAppCanvasRecording();
    }

    const displaySurface = captureMode === "full_screen" ? "monitor" : (captureMode === "window" ? "window" : "browser");
    // IMPORTANTE: Si audioSource == 'tts_only', pedimos audio: false a getDisplayMedia para evitar eco en Windows Chrome
    const captureSystemAudio = tourState.settings.audioSource === "system_and_tts";

    const constraints = {
        video: {
            frameRate: tourState.settings.fps || 30,
            displaySurface: displaySurface,
        },
        audio: captureSystemAudio
            ? {
                  echoCancellation: tourState.settings.echoCancellation,
                  noiseSuppression: tourState.settings.echoCancellation,
                  autoGainControl: false,
              }
            : false,
        preferCurrentTab: captureMode === "app_only",
        selfBrowserSurface: captureMode === "app_only" ? "include" : "exclude",
        systemAudio: captureSystemAudio ? "include" : "exclude",
    };

    if (captureMode === "full_screen" && document.documentElement.requestFullscreen && !document.fullscreenElement) {
        try { await document.documentElement.requestFullscreen(); } catch (_e) {}
    }

    try {
        const displayStream = await navigator.mediaDevices.getDisplayMedia(constraints);
        tourState.displayStream = displayStream;

        const videoTracks = displayStream.getVideoTracks();
        const audioTracks = buildCleanAudioPipeline(displayStream);
        const combinedStream = new MediaStream([...videoTracks, ...audioTracks]);
        const mime = resolveBestMimeType(tourState.settings.videoCodec);
        tourState.activeMimeType = mime;

        tourState.recordedChunks = [];
        const recorder = new MediaRecorder(combinedStream, {
            mimeType: mime,
            audioBitsPerSecond: tourState.settings.audioBitrate,
            videoBitsPerSecond: tourState.settings.videoBitrate,
        });
        recorder.ondataavailable = (ev) => {
            if (ev.data && ev.data.size > 0) tourState.recordedChunks.push(ev.data);
        };
        videoTracks[0].onended = () => {
            if (tourState.active) stopAndUploadRecording();
        };
        recorder.start(500);
        tourState.mediaRecorder = recorder;
        tourState.recording = true;
        tourState.captureEngine = "display_media";
        return true;
    } catch (_err) {
        return startHttpAppCanvasRecording();
    }
}

export class InnovaGlobalTourOverlay extends Component {
    setup() {
        this.state = useState(tourState);
    }

    async onStartRecordingManual() {
        if (tourState.recording) return;
        if (tourState.timer) clearTimeout(tourState.timer);
        const ok = await startBrowserScreenCapture(tourState.captureMode);
        if (ok) {
            tourState.paused = false;
            runNextTourStep(tourState.currentIndex || 0);
        }
    }

    onTogglePause() {
        tourState.paused = !tourState.paused;
        if (tourState.paused) {
            if (tourState.timer) clearTimeout(tourState.timer);
            if (tourState.audioEl) tourState.audioEl.pause();
            if (tourState.mediaRecorder && tourState.mediaRecorder.state === "recording") {
                tourState.mediaRecorder.pause();
            }
        } else {
            if (tourState.mediaRecorder && tourState.mediaRecorder.state === "paused") {
                tourState.mediaRecorder.resume();
            }
            runNextTourStep(tourState.currentIndex);
        }
    }

    onPrevScene() {
        if (tourState.timer) clearTimeout(tourState.timer);
        tourState.paused = false;
        runNextTourStep(Math.max(0, tourState.currentIndex - 1));
    }

    onNextScene() {
        if (tourState.timer) clearTimeout(tourState.timer);
        tourState.paused = false;
        runNextTourStep(tourState.currentIndex + 1);
    }

    async stopTour() {
        if (tourState.timer) clearTimeout(tourState.timer);
        if (tourState.audioEl) {
            tourState.audioEl.pause();
            tourState.audioEl = null;
        }
        const pid = tourState.projectId;
        await stopAndUploadRecording();
        await returnToProjectForm(pid);
    }
}
InnovaGlobalTourOverlay.template = "innova_tour_video.LiveTourRunnerHUD";
registry.category("main_components").add("InnovaGlobalTourOverlay", {
    Component: InnovaGlobalTourOverlay,
});

async function launchLiveTourAction(env, action) {
    const params = (action && action.params) || {};
    const projectId = params.project_id;
    if (!projectId) return;

    if (tourState.timer) clearTimeout(tourState.timer);
    if (tourState.audioEl) tourState.audioEl.pause();

    tourState.orm = env.services.orm;
    tourState.action = env.services.action;
    tourState.notification = env.services.notification;
    tourState.projectId = projectId;
    tourState.paused = false;
    tourState.uploading = false;

    const data = await tourState.orm.call(
        "innova.tour.video.project",
        "get_live_tour_playback_payload",
        [projectId]
    );
    tourState.projectName = data.project_name || "";
    tourState.scenes = data.scenes || [];
    tourState.captureMode = data.capture_mode || "app_only";
    tourState.autoDownloadLocal = Boolean(data.auto_download_local);
    tourState.enableSubtitles = data.enable_subtitles !== false;
    tourState.settings = {
        fps: Number(data.fps || 30),
        videoCodec: data.video_codec_preference || "auto",
        videoBitrate: (Number(data.video_bitrate_kbps || 4500)) * 1000,
        audioSource: data.audio_capture_source || "tts_only",
        audioSampleRate: data.audio_sample_rate || "auto",
        audioBitrate: (Number(data.audio_bitrate_kbps || 192)) * 1000,
        audioGain: Number(data.audio_gain || 0.85),
        echoCancellation: data.enable_echo_cancellation !== false,
    };
    tourState.currentIndex = 0;
    tourState.active = true;

    if (data.auto_record_on_start) {
        const ok = await startBrowserScreenCapture(tourState.captureMode);
        if (!ok && tourState.notification) {
            tourState.notification.add(
                "Para Pantalla Completa en HTTPS pulsa 'Grabar Pantalla' en la barra inferior.",
                { type: "warning" }
            );
        }
    }
    runNextTourStep(0);
}

registry.category("actions").add("innova_tour_video.LiveTourRunner", launchLiveTourAction);
