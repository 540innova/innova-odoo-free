/** @odoo-module **/

import { Component, useState, onWillStart } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

export class ExpressLaunchpad extends Component {
    static template = "innova_express_ux.ExpressLaunchpad";

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.notification = useService("notification");
        this.state = useState({
            userName: "",
            role: "sales",
            mode: "express",
            cards: [],
            kpis: { draft_count: 0, confirmed_count: 0, preset_count: 0 },
        });

        onWillStart(async () => {
            await this.loadLaunchpad();
        });
    }

    async loadLaunchpad(roleOverride = null) {
        try {
            const payload = await this.orm.call("res.users", "get_launchpad_payload", [roleOverride]);
            if (payload) {
                this.state.userName = payload.user_name || "";
                this.state.role = payload.role || "sales";
                this.state.mode = payload.mode || "express";
                this.state.cards = payload.cards || [];
                this.state.kpis = payload.kpis || this.state.kpis;
            }
        } catch (err) {
            this.notification.add("Error cargando Inicio Rápido: " + (err.message || err), { type: "danger" });
        }
    }

    async onSwitchRole(role) {
        try {
            await this.orm.call("res.users", "set_my_ux_role", [role]);
            await this.loadLaunchpad(role);
            this.notification.add("Espacio de trabajo actualizado.", { type: "info" });
        } catch (err) {
            this.notification.add("No se pudo cambiar el rol: " + (err.message || err), { type: "danger" });
        }
    }

    async onOpenCard(card) {
        if (card.action_type === "client") {
            await this.action.doAction({
                type: "ir.actions.client",
                tag: card.tag,
                name: card.title,
            });
        } else if (card.action_type === "window") {
            await this.action.doAction({
                type: "ir.actions.act_window",
                name: card.title,
                res_model: card.res_model,
                views: [[false, "list"], [false, "form"]],
                domain: card.domain || [],
            });
        }
    }
}

registry.category("actions").add("innova_express_ux.launchpad", ExpressLaunchpad);
