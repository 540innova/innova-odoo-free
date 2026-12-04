/** @odoo-module **/

import { Component, markup, onMounted, onPatched, onWillUnmount, onWillUpdateProps, useRef, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { standardFieldProps } from "@web/views/fields/standard_field_props";
import { InnovaCad3DEngine } from "@innova_interactive_3d_viewer/js/innova_cad3d_engine";

export class InnovaEngineeringWorkbenchWidget extends Component {
    static template = "innova_engineering_workbench.InnovaEngineeringWorkbenchWidget";
    static props = {
        ...standardFieldProps,
    };

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.notification = useService("notification");
        this.canvas3dRef = useRef("wbCanvas3d");
        this.engine3d = null;
        this._mountedCanvasEl = null;
        this._dragging = false;
        this._lastX = 0;
        this._lastY = 0;

        const initial = this._parseRawState(this.props.record.data[this.props.name]);
        this.state = useState({
            wb: initial,
            viewMode: "2d", // '2d' | '3d'
            isBusy: false,
            aiPrompt: "",
            openPercent: 0,
            isAnimating: false,
            clipMode: "none",
            clipPercent: 50,
            wireframe: false,
        });

        onMounted(() => {
            this._sync3DEngineLifecycle();
        });

        onPatched(() => {
            this._sync3DEngineLifecycle();
        });

        onWillUpdateProps((nextProps) => {
            const updated = this._parseRawState(nextProps.record.data[nextProps.name]);
            this.state.wb = updated;
        });

        onWillUnmount(() => {
            this._dispose3DEngine();
        });
    }

    _parseRawState(raw) {
        const empty = {
            id: 0,
            name: "Diseño de Ingeniería",
            code: "",
            currency_symbol: "Bs",
            values: {},
            kpis: {},
            options: { series: [], colors: [], dvh_compositions: [], meeting_stiles: [] },
            is_compound: false,
            cells: [],
            technical_svg: "",
            geometry_3d_json: "{}",
            cascade_log_html: "",
        };
        if (!raw) return empty;
        try {
            const parsed = typeof raw === "string" ? JSON.parse(raw) : raw;
            return Object.assign(empty, parsed);
        } catch (e) {
            return empty;
        }
    }

    get svgMarkup() {
        return markup(this.state.wb.technical_svg || "");
    }

    get cascadeLogMarkup() {
        return markup(this.state.wb.cascade_log_html || "");
    }

    get selectedColorHex() {
        const cid = this.state.wb.values.innova_color_id;
        const found = (this.state.wb.options.colors || []).find((c) => c.id === cid);
        return found ? found.hex : "#1e293b";
    }

    get selectedDvhDetail() {
        const did = this.state.wb.values.dvh_composition_id;
        return (this.state.wb.options.dvh_compositions || []).find((d) => d.id === did) || null;
    }

    _sync3DEngineLifecycle() {
        if (this.state.viewMode !== "3d") {
            if (this.engine3d) {
                this._dispose3DEngine();
            }
            return;
        }
        const canvas = this.canvas3dRef.el;
        if (!canvas) return;

        if (!this.engine3d || this._mountedCanvasEl !== canvas) {
            this._dispose3DEngine();
            try {
                this.engine3d = new InnovaCad3DEngine(canvas);
                this._mountedCanvasEl = canvas;
                this._pushCurrentGeometryTo3D(true);
            } catch (e) {
                console.warn("3D mount error:", e);
            }
        } else {
            this._pushCurrentGeometryTo3D(false);
        }
    }

    _pushCurrentGeometryTo3D(resetCamera = false) {
        if (!this.engine3d) return;
        const prevYaw = this.engine3d.yaw;
        const prevPitch = this.engine3d.pitch;
        const prevDist = this.engine3d.distance;
        try {
            const geom = JSON.parse(this.state.wb.geometry_3d_json || "{}");
            this.engine3d.loadGeometry(geom);
            if (!resetCamera) {
                this.engine3d.yaw = prevYaw;
                this.engine3d.pitch = prevPitch;
                this.engine3d.distance = prevDist;
            }
            this.engine3d.isAnimating = this.state.isAnimating;
            if (!this.state.isAnimating) {
                this.engine3d.openRatio = (this.state.openPercent || 0) / 100.0;
            }
            this.engine3d.clipMode = this.state.clipMode;
            this.engine3d.clipRatio = (this.state.clipPercent || 50) / 100.0;
            this.engine3d.renderFrame();
        } catch (e) {
            console.warn("3D geometry sync error:", e);
        }
    }

    async patchField(fieldName, rawValue) {
        const resId = this.props.record.resId;
        this.state.wb.values[fieldName] = rawValue;
        this.state.isBusy = true;
        try {
            if (!resId) {
                // Auto-create draft on first interaction when creating a new design directly in Workbench
                const draftPayload = Object.assign({}, this.state.wb.values, {
                    name: this.props.record.data.name || this.state.wb.name || "Diseño Rápido Workbench 540",
                    [fieldName]: rawValue,
                });
                const createdState = await this.orm.call(
                    "product.scheme.design",
                    "action_workbench_create_draft_and_recalc",
                    [draftPayload]
                );
                if (createdState && createdState.id) {
                    this.state.wb = createdState;
                    this._pushCurrentGeometryTo3D(true);
                    await this.action.doAction({
                        type: "ir.actions.act_window",
                        res_model: "product.scheme.design",
                        res_id: createdState.id,
                        view_mode: "form",
                        views: [[false, "form"]],
                        target: "current",
                    });
                }
                return;
            }

            const newState = await this.orm.call(
                "product.scheme.design",
                "action_workbench_patch_and_recalc",
                [[resId], { [fieldName]: rawValue }]
            );
            if (newState) {
                this.state.wb = newState;
                this._pushCurrentGeometryTo3D(false);
            }
        } finally {
            this.state.isBusy = false;
        }
    }

    async onSelectIntChange(fieldName, ev) {
        const val = ev.target.value ? parseInt(ev.target.value, 10) : false;
        await this.patchField(fieldName, val);
    }

    async onSelectStrChange(fieldName, ev) {
        await this.patchField(fieldName, ev.target.value);
    }

    async onNumberChange(fieldName, ev, isInt = false) {
        const num = isInt ? parseInt(ev.target.value || "1", 10) : parseFloat(ev.target.value || "0");
        if (!isNaN(num)) {
            await this.patchField(fieldName, num);
        }
    }

    async onToggleBool(fieldName) {
        const nextVal = !this.state.wb.values[fieldName];
        await this.patchField(fieldName, nextVal);
    }

    async onCellFieldChange(cellId, fieldName, value) {
        const resId = this.props.record.resId;
        if (!resId) return;
        this.state.isBusy = true;
        try {
            const newState = await this.orm.call(
                "product.scheme.design",
                "action_workbench_update_cell",
                [[resId], cellId, { [fieldName]: value }]
            );
            if (newState) {
                this.state.wb = newState;
                this._pushCurrentGeometryTo3D(false);
            }
        } finally {
            this.state.isBusy = false;
        }
    }

    switchViewport(mode) {
        this.state.viewMode = mode;
    }

    _dispose3DEngine() {
        if (this.engine3d) {
            this.engine3d.dispose();
            this.engine3d = null;
            this._mountedCanvasEl = null;
        }
    }

    on3dMouseDown(ev) {
        this._dragging = true;
        this._lastX = ev.clientX;
        this._lastY = ev.clientY;
    }

    on3dMouseMove(ev) {
        if (!this._dragging || !this.engine3d) return;
        const dx = ev.clientX - this._lastX;
        const dy = ev.clientY - this._lastY;
        this._lastX = ev.clientX;
        this._lastY = ev.clientY;
        this.engine3d.yaw -= dx * 0.008;
        this.engine3d.pitch = Math.max(-1.45, Math.min(1.48, this.engine3d.pitch + dy * 0.008));
    }

    on3dMouseUp() {
        this._dragging = false;
    }

    on3dWheel(ev) {
        ev.preventDefault();
        if (!this.engine3d) return;
        this.engine3d.distance = Math.max(0.5, Math.min(18.0, this.engine3d.distance * (ev.deltaY > 0 ? 1.1 : 0.9)));
    }

    toggle3dAnim() {
        this._sync3DEngineLifecycle();
        if (!this.engine3d) return;
        this.state.isAnimating = !this.state.isAnimating;
        this.engine3d.isAnimating = this.state.isAnimating;
        if (this.state.isAnimating && this.engine3d.openRatio >= 0.98) {
            this.engine3d.animDir = -1;
        } else if (this.state.isAnimating && this.engine3d.openRatio <= 0.02) {
            this.engine3d.animDir = 1;
        }
    }

    on3dClipChange(ev) {
        const mode = ev.target.value;
        this.state.clipMode = mode;
        this._sync3DEngineLifecycle();
        if (this.engine3d) {
            this.engine3d.clipMode = mode;
            this.engine3d.renderFrame();
        }
    }

    on3dClipSlider(ev) {
        const val = parseInt(ev.target.value || "50", 10);
        this.state.clipPercent = val;
        if (this.engine3d) {
            this.engine3d.clipRatio = val / 100.0;
            this.engine3d.renderFrame();
        }
    }

    async triggerRecalculateAll() {
        const resId = this.props.record.resId;
        if (!resId) {
            await this.patchField("width_std", this.state.wb.values.width_std || 1200.0);
            return;
        }
        this.state.isBusy = true;
        try {
            const newState = await this.orm.call(
                "product.scheme.design",
                "action_workbench_patch_and_recalc",
                [[resId], {}]
            );
            if (newState) {
                this.state.wb = newState;
                this._pushCurrentGeometryTo3D(false);
            }
            this.notification.add("Receta, cascada de propiedades, estructura y costos actualizados.", { type: "success" });
        } finally {
            this.state.isBusy = false;
        }
    }


    async runAiCopilot() {
        const prompt = (this.state.aiPrompt || "").trim();
        if (!prompt) {
            this.notification.add("Escribe una descripción técnica (ej. Línea 25 2400x1800 con banderola y fijos).", { type: "warning" });
            return;
        }
        this.state.isBusy = true;
        try {
            let recId = this.props.record && this.props.record.resId;
            if (!recId) {
                const draft = await this.orm.call("product.scheme.design", "action_workbench_create_draft_and_recalc", [{}]);
                recId = draft.id;
                if (this.props.record && this.props.record.model) {
                    await this.props.record.model.load({ resId: recId });
                }
            }
            const newState = await this.orm.call("product.scheme.design", "action_workbench_run_ai_prompt", [[recId], prompt]);
            if (newState && typeof newState === "object") {
                this.state.wb = newState;
                if (typeof this._render3dScene === "function") {
                    this._render3dScene();
                }
            }
            this.notification.add("Copiloto IA aplicado al diseño en vivo.", { type: "success" });
        } catch (err) {
            this.notification.add("Error en Copiloto IA: " + (err.message || err), { type: "danger" });
        } finally {
            this.state.isBusy = false;
        }
    }

    async openFormulaStudio() {
        const recId = this.props.record && this.props.record.resId;
        if (!recId) {
            this.notification.add("Guarda o configura primero una medida antes de abrir el Laboratorio de Fórmulas.", { type: "warning" });
            return;
        }
        const action = await this.orm.call("product.scheme.design", "action_open_formula_studio_from_workbench", [[recId]]);
        if (action) {
            await this.action.doAction(action, {
                onClose: async () => {
                    await this.triggerRecalculateAll();
                },
            });
        }
    }

    async openClassicForm() {
        const resId = this.props.record.resId;
        if (!resId) {
            await this.patchField("width_std", this.state.wb.values.width_std || 1200.0);
            return;
        }
        const act = await this.orm.call("product.scheme.design", "action_open_classic_scheme_form", [[resId]]);
        if (act) {
            await this.action.doAction(act);
        }
    }
}

registry.category("fields").add("innova_engineering_workbench", {
    component: InnovaEngineeringWorkbenchWidget,
    supportedTypes: ["text", "char"],
});
