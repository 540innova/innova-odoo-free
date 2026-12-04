/** @odoo-module **/

import { Component, onMounted, onWillUnmount, onWillUpdateProps, useRef, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { standardFieldProps } from "@web/views/fields/standard_field_props";
import { InnovaCad3DEngine } from "./innova_cad3d_engine";

export class InnovaInteractive3dWidget extends Component {
    static template = "innova_interactive_3d_viewer.InnovaInteractive3dWidget";
    static props = {
        ...standardFieldProps,
    };

    setup() {
        this.canvasRef = useRef("cadCanvas");
        this.orm = useService("orm");
        this.notification = useService("notification");
        this.engine = null;
        this._dragging = false;
        this._panning = false;
        this._lastX = 0;
        this._lastY = 0;

        this.state = useState({
            openPercent: 0,
            isAnimating: false,
            clipMode: "none",
            clipPercent: 50,
            wireframe: false,
            webglError: "",
            dimSummary: "",
        });

        onMounted(() => {
            this._initEngine();
        });

        onWillUpdateProps((nextProps) => {
            const raw = nextProps.record.data[nextProps.name];
            if (this.engine && raw) {
                this._loadJsonIntoEngine(raw);
            }
        });

        onWillUnmount(() => {
            if (this.engine) {
                this.engine.dispose();
                this.engine = null;
            }
        });
    }

    _initEngine() {
        const canvas = this.canvasRef.el;
        if (!canvas) return;
        try {
            this.engine = new InnovaCad3DEngine(canvas);
            const raw = this.props.record.data[this.props.name];
            if (raw) {
                this._loadJsonIntoEngine(raw);
            }
        } catch (err) {
            this.state.webglError = err.message || "Error inicializando WebGL 3D";
        }
    }

    _loadJsonIntoEngine(rawJson) {
        try {
            const data = typeof rawJson === "string" ? JSON.parse(rawJson) : rawJson;
            this.engine.loadGeometry(data);
            this.state.dimSummary = `${Math.round(data.width_mm || 0)} × ${Math.round(data.height_mm || 0)} mm · Prof. ${Math.round(data.profile_depth_mm || 0)} mm`;
        } catch (e) {
            console.warn("Invalid 3D JSON:", e);
        }
    }

    onMouseDown(ev) {
        this._dragging = true;
        this._panning = ev.button === 2 || ev.shiftKey;
        this._lastX = ev.clientX;
        this._lastY = ev.clientY;
    }

    onMouseMove(ev) {
        if (!this._dragging || !this.engine) return;
        const dx = ev.clientX - this._lastX;
        const dy = ev.clientY - this._lastY;
        this._lastX = ev.clientX;
        this._lastY = ev.clientY;

        if (this._panning) {
            this.engine.target[0] -= dx * 0.002 * this.engine.distance;
            this.engine.target[1] += dy * 0.002 * this.engine.distance;
        } else {
            this.engine.yaw -= dx * 0.008;
            this.engine.pitch = Math.max(-1.45, Math.min(1.48, this.engine.pitch + dy * 0.008));
        }
    }

    onMouseUp() {
        this._dragging = false;
        this._panning = false;
    }

    onWheel(ev) {
        ev.preventDefault();
        if (!this.engine) return;
        const factor = ev.deltaY > 0 ? 1.1 : 0.9;
        this.engine.distance = Math.max(0.5, Math.min(18.0, this.engine.distance * factor));
    }

    setCamera(preset) {
        if (this.engine) {
            this.engine.setCameraPreset(preset);
        }
    }

    toggleAnimation() {
        if (!this.engine) return;
        this.state.isAnimating = !this.state.isAnimating;
        this.engine.isAnimating = this.state.isAnimating;
    }

    onOpenSliderInput(ev) {
        const val = parseInt(ev.target.value || "0", 10);
        this.state.openPercent = val;
        this.state.isAnimating = false;
        if (this.engine) {
            this.engine.isAnimating = false;
            this.engine.openRatio = val / 100.0;
        }
    }

    onClipModeChange(ev) {
        const mode = ev.target.value;
        this.state.clipMode = mode;
        if (this.engine) {
            this.engine.clipMode = mode;
        }
    }

    onClipSliderInput(ev) {
        const val = parseInt(ev.target.value || "50", 10);
        this.state.clipPercent = val;
        if (this.engine) {
            this.engine.clipRatio = val / 100.0;
        }
    }

    toggleWireframe() {
        this.state.wireframe = !this.state.wireframe;
        if (this.engine) {
            this.engine.wireframeMode = this.state.wireframe;
        }
    }

    async captureSnapshot() {
        if (!this.engine) return;
        const resId = this.props.record.resId;
        const resModel = this.props.record.resModel;
        if (!resId) {
            this.notification.add("Guarde el diseño primero antes de capturar la imagen 3D.", { type: "warning" });
            return;
        }
        const dataUrl = this.engine.capturePngDataUrl();
        await this.orm.call(resModel, "action_save_3d_snapshot", [[resId], dataUrl]);
        await this.props.record.load();
        this.notification.add("Captura 3D en alta resolución guardada en el registro.", { type: "success" });
    }
}

registry.category("fields").add("innova_interactive_3d", {
    component: InnovaInteractive3dWidget,
    supportedTypes: ["text", "char"],
});
