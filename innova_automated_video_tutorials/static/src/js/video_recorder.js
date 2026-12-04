/** @odoo-module **/

import { Component, onMounted, onWillStart, useRef, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

export class InnovaAutoVideoRecorder extends Component {
    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.notification = useService("notification");
        this.canvasRef = useRef("stageCanvas");

        const params = (this.props.action && this.props.action.params) || {};
        this.tutorialId = params.tutorial_id || false;

        this.state = useState({
            tutorial: {},
            scenes: [],
            activeSceneIndex: -1,
            isRecording: false,
            statusMessage: "Listo para grabar",
            recordedVideoUrl: "",
            savedFilename: "",
        });

        onWillStart(async () => {
            if (this.tutorialId) {
                const data = await this.orm.call(
                    "innova.video.tutorial",
                    "get_recorder_script_payload",
                    [this.tutorialId]
                );
                if (!data.error) {
                    this.state.tutorial = data;
                    this.state.scenes = data.scenes || [];
                }
            }
        });

        onMounted(() => {
            this.drawSceneFrame(
                this.state.scenes[0] || { name: "540 Innova Pro Enterprise", narration_text: "Pulse Iniciar Grabación Automatizada para producir el videotutorial." },
                0,
                0.2
            );
        });
    }

    _pickSpanishVoice(role) {
        if (!("speechSynthesis" in window)) return null;
        const voices = window.speechSynthesis.getVoices() || [];
        const esVoices = voices.filter((v) => (v.lang || "").toLowerCase().startsWith("es"));
        if (!esVoices.length) return null;

        const femaleHints = ["female", "mujer", "dalia", "elvira", "sabina", "helena", "paulina", "monica", "laura", "sofia", "maria"];
        const maleHints = ["male", "hombre", "varon", "jorge", "alvaro", "pablo", "diego", "carlos", "raul", "miguel"];

        if (role === "female") {
            return esVoices.find((v) => femaleHints.some((h) => v.name.toLowerCase().includes(h))) || esVoices[0];
        }
        return esVoices.find((v) => maleHints.some((h) => v.name.toLowerCase().includes(h))) || esVoices[esVoices.length - 1];
    }

    _speakSpanish(text, role, speed) {
        return new Promise((resolve) => {
            if (!("speechSynthesis" in window) || !text) {
                setTimeout(resolve, 2500);
                return;
            }
            window.speechSynthesis.cancel();
            const utter = new SpeechSynthesisUtterance(text);
            utter.lang = "es-ES";
            utter.rate = speed || 1.0;
            utter.pitch = role === "female" ? 1.08 : 0.92;
            const voice = this._pickSpanishVoice(role);
            if (voice) utter.voice = voice;

            let finished = false;
            const done = () => {
                if (!finished) {
                    finished = true;
                    resolve();
                }
            };
            utter.onend = done;
            utter.onerror = done;
            setTimeout(done, Math.max(3000, text.length * 75));
            window.speechSynthesis.speak(utter);
        });
    }

    drawSceneFrame(scene, stepIndex, progressRatio) {
        const canvas = this.canvasRef.el;
        if (!canvas) return;
        const ctx = canvas.getContext("2d");
        const W = canvas.width;
        const H = canvas.height;

        const grad = ctx.createLinearGradient(0, 0, W, H);
        grad.addColorStop(0, "#0f172a");
        grad.addColorStop(1, "#1e293b");
        ctx.fillStyle = grad;
        ctx.fillRect(0, 0, W, H);

        ctx.fillStyle = "#0284c7";
        ctx.fillRect(0, 0, W, 56);
        ctx.fillStyle = "#ffffff";
        ctx.font = "bold 22px sans-serif";
        ctx.fillText(`540 INNOVA PRO ENTERPRISE  |  ${this.state.tutorial.code || "VID"}`, 28, 36);

        const roleLabel = scene.speaker_role === "male" ? "LOCUCIÓN: VARÓN (ES)" : "LOCUCIÓN: MUJER (ES)";
        ctx.fillStyle = scene.speaker_role === "male" ? "#2563eb" : "#db2777";
        ctx.fillRect(W - 270, 12, 242, 32);
        ctx.fillStyle = "#ffffff";
        ctx.font = "bold 15px sans-serif";
        ctx.fillText(roleLabel, W - 252, 33);

        ctx.fillStyle = "#ffffff";
        ctx.fillRect(48, 86, W - 96, H - 250);

        ctx.fillStyle = "#0f172a";
        ctx.font = "bold 28px sans-serif";
        ctx.fillText(`Paso ${stepIndex + 1}: ${scene.name || ""}`, 80, 140);

        ctx.fillStyle = "#475569";
        ctx.font = "18px monospace";
        ctx.fillText(`Vista Odoo Activa: ${scene.target_action_xmlid || "540 Innova Pro"}`, 80, 178);

        const boxX = 110 + Math.sin(progressRatio * Math.PI) * 180;
        const boxY = 220 + Math.cos(progressRatio * Math.PI) * 45;
        ctx.strokeStyle = "#f59e0b";
        ctx.lineWidth = 4;
        ctx.strokeRect(boxX, boxY, 440, 140);
        ctx.fillStyle = "rgba(245, 158, 11, 0.12)";
        ctx.fillRect(boxX, boxY, 440, 140);

        ctx.fillStyle = "rgba(2, 6, 23, 0.92)";
        ctx.fillRect(48, H - 140, W - 96, 110);
        ctx.strokeStyle = "#38bdf8";
        ctx.lineWidth = 2;
        ctx.strokeRect(48, H - 140, W - 96, 110);

        ctx.fillStyle = "#f8fafc";
        ctx.font = "21px sans-serif";
        const words = (scene.narration_text || "").split(" ");
        let line1 = "";
        let line2 = "";
        for (const w of words) {
            if ((line1 + " " + w).length < 88) line1 += (line1 ? " " : "") + w;
            else line2 += (line2 ? " " : "") + w;
        }
        ctx.fillText(line1, 74, H - 94);
        if (line2) ctx.fillText(line2.slice(0, 92), 74, H - 58);
    }

    async startAutomatedRecording() {
        if (!this.state.scenes.length) {
            this.notification.add("No hay escenas configuradas en este tutorial.", { type: "warning" });
            return;
        }
        const canvas = this.canvasRef.el;
        if (!canvas || typeof MediaRecorder === "undefined") {
            this.notification.add("Este navegador no soporta MediaRecorder HTML5.", { type: "danger" });
            return;
        }

        this.state.isRecording = true;
        this.state.recordedVideoUrl = "";
        this.state.statusMessage = "Grabando escenas y locución...";

        const stream = canvas.captureStream(25);
        const chunks = [];
        const recorder = new MediaRecorder(stream, { mimeType: "video/webm" });
        recorder.ondataavailable = (ev) => {
            if (ev.data && ev.data.size > 0) chunks.push(ev.data);
        };

        const startTime = Date.now();
        recorder.start(250);

        let animActive = true;
        let currentIdx = 0;
        let phase = 0;
        const animTimer = setInterval(() => {
            if (!animActive) return;
            phase = (phase + 0.05) % 1.0;
            const sc = this.state.scenes[currentIdx] || this.state.scenes[0];
            this.drawSceneFrame(sc, currentIdx, phase);
        }, 80);

        for (let i = 0; i < this.state.scenes.length; i++) {
            currentIdx = i;
            this.state.activeSceneIndex = i;
            const sc = this.state.scenes[i];
            this.state.statusMessage = `Grabando escena ${i + 1} de ${this.state.scenes.length}...`;
            await this._speakSpanish(sc.narration_text, sc.speaker_role, this.state.tutorial.voice_speed);
            await new Promise((r) => setTimeout(r, (sc.pause_after_sec || 1.0) * 1000));
        }

        animActive = false;
        clearInterval(animTimer);

        await new Promise((resolve) => {
            recorder.onstop = resolve;
            recorder.stop();
        });

        const totalSec = (Date.now() - startTime) / 1000.0;
        const blob = new Blob(chunks, { type: "video/webm" });
        this.state.recordedVideoUrl = URL.createObjectURL(blob);

        const base64Data = await new Promise((resolve) => {
            const reader = new FileReader();
            reader.onloadend = () => resolve(reader.result);
            reader.readAsDataURL(blob);
        });

        const saveRes = await this.orm.call("innova.video.tutorial", "save_recorded_video", [
            this.tutorialId,
            base64Data,
            false,
            totalSec,
        ]);

        this.state.isRecording = false;
        this.state.activeSceneIndex = -1;
        this.state.savedFilename = saveRes.filename || "Videotutorial_540Innova.webm";
        this.state.statusMessage = "Video guardado en Odoo";
        this.notification.add("Videotutorial grabado y guardado exitosamente.", { type: "success" });
    }

    goBackToForm() {
        this.action.doAction({
            type: "ir.actions.act_window",
            res_model: "innova.video.tutorial",
            res_id: this.tutorialId,
            view_mode: "form",
            views: [[false, "form"]],
            target: "current",
        });
    }
}

InnovaAutoVideoRecorder.template = "innova_automated_video_tutorials.AutoVideoRecorderTemplate";
registry.category("actions").add("innova_automated_video_tutorials.AutoVideoRecorderAction", InnovaAutoVideoRecorder);
