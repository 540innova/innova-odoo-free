/** @odoo-module **/

import { Component, useState, onWillStart } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

const MODE_META = {
    express: {
        label: "Modo Express",
        icon: "fa-bolt",
        badgeClass: "btn-success text-white",
        toast: "Modo Express activado: interfaz simplificada para cotización rápida.",
    },
    standard: {
        label: "Estándar",
        icon: "fa-sliders",
        badgeClass: "btn-primary text-white",
        toast: "Modo Estándar activado: comparador comercial y captura de obra.",
    },
    expert: {
        label: "Ingeniería",
        icon: "fa-cogs",
        badgeClass: "btn-dark text-white",
        toast: "Modo Experto activado: todas las herramientas de ingeniería visibles.",
    },
};

const TOUR_STEPS = [
    {
        title: "1. Tu Nivel Comercial y Modo UX",
        body: "El botón superior muestra tu modo activo según tu plan (Taller, Fábrica o Industrial). Puedes alternar entre los modos incluidos en tu licencia en 1 clic.",
    },
    {
        title: "2. Selecciona Estilo o Dicta por Voz",
        body: "En el Cotizador Móvil, toca una tarjeta visual (Corrediza, Batiente, Proyectante) o usa el micrófono para dictar medidas.",
    },
    {
        title: "3. Ingresa Medidas y Ambiente",
        body: "Escribe Ancho (W) y Alto (H) en milímetros, elige el ambiente (Sala, Fachada, Balcón) y adjunta foto del vano si estás en obra.",
    },
    {
        title: "4. Cierra la Venta en 1 Toque",
        body: "Presiona 'Agregar Diseño', revisa el anticipo y envía la cotización PDF directamente por WhatsApp al cliente.",
    },
];

export class ExpressUxSystray extends Component {
    static template = "innova_express_ux.ExpressUxSystray";

    setup() {
        this.orm = useService("orm");
        this.notification = useService("notification");
        this.tourSteps = TOUR_STEPS;
        this.state = useState({
            mode: "express",
            tier: "industrial",
            tierBadge: "INDUSTRIAL",
            allowedModes: ["express", "standard", "expert"],
            upgradeHint: "",
            loading: false,
            showTour: false,
            tourStep: 0,
            tourStartedAt: 0,
        });

        onWillStart(async () => {
            try {
                const res = await this.orm.call("res.users", "get_my_ux_mode", []);
                if (res) {
                    this.state.mode = res.mode || "express";
                    this.state.tier = res.tier || "industrial";
                    this.state.tierBadge = res.tier_badge || "INDUSTRIAL";
                    this.state.allowedModes = res.allowed_modes || ["express"];
                    this.state.upgradeHint = res.upgrade_hint || "";
                }
            } catch (_) {
                this.state.mode = "express";
            }
            this.applyBodyAttributes(this.state.mode, this.state.tier);
        });
    }

    get modeLabel() {
        const base = (MODE_META[this.state.mode] || MODE_META.express).label;
        return `${this.state.tierBadge} · ${base}`;
    }

    get modeIcon() {
        return (MODE_META[this.state.mode] || MODE_META.express).icon;
    }

    get modeBadgeClass() {
        return (MODE_META[this.state.mode] || MODE_META.express).badgeClass;
    }

    get currentTourStep() {
        return this.tourSteps[this.state.tourStep] || this.tourSteps[0];
    }

    applyBodyAttributes(mode, tier) {
        if (document && document.body) {
            document.body.setAttribute("data-innova-ux-mode", mode || "express");
            document.body.setAttribute("data-innova-tier", tier || "industrial");
        }
    }

    async onCycleMode() {
        if (this.state.loading) return;
        const allowed = this.state.allowedModes;
        if (allowed.length <= 1) {
            this.notification.add(
                this.state.upgradeHint || "Tu plan actual opera exclusivamente en Modo Express.",
                { type: "warning" }
            );
            return;
        }
        const idx = allowed.indexOf(this.state.mode);
        const nextMode = allowed[(idx + 1) % allowed.length];
        this.state.loading = true;
        try {
            await this.orm.call("res.users", "set_my_ux_mode", [nextMode]);
            await this.orm.call("innova.express.metric", "log_ux_event", ["mode_switch", 0, nextMode]);
            this.state.mode = nextMode;
            this.applyBodyAttributes(nextMode, this.state.tier);
            const meta = MODE_META[nextMode] || MODE_META.express;
            this.notification.add(meta.toast, { type: "info" });
        } catch (err) {
            this.notification.add(err.message || "No se pudo cambiar el modo UX.", { type: "warning" });
        } finally {
            this.state.loading = false;
        }
    }

    onToggleTour() {
        this.state.showTour = !this.state.showTour;
        if (this.state.showTour) {
            this.state.tourStep = 0;
            this.state.tourStartedAt = Date.now();
        }
    }

    onCloseTour() { this.state.showTour = false; }
    onPrevTourStep() { if (this.state.tourStep > 0) this.state.tourStep -= 1; }
    onNextTourStep() { if (this.state.tourStep < this.tourSteps.length - 1) this.state.tourStep += 1; }

    async onFinishTour() {
        const elapsedSec = Math.max(1, Math.round((Date.now() - (this.state.tourStartedAt || Date.now())) / 1000));
        this.state.showTour = false;
        try {
            await this.orm.call("innova.express.metric", "log_ux_event", ["tour_completed", elapsedSec, "Guía 60s"]);
            this.notification.add("¡Guía completada! Ya estás listo para cotizar.", { type: "success" });
        } catch (_) {}
    }
}

registry.category("systray").add(
    "innova_express_ux.ExpressUxSystray",
    { Component: ExpressUxSystray },
    { sequence: 25 }
);
