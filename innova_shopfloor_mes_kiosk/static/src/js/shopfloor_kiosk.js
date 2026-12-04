/** @odoo-module **/

import { Component, onWillStart, onWillUnmount, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

export class InnovaShopfloorKiosk extends Component {
    setup() {
        this.orm = useService("orm");
        this.notification = useService("notification");

        this.state = useState({
            stations: [],
            activeStation: {},
            employees: [],
            selectedOperatorId: false,
            workorders: [],
            breakages: [],
            kpis: {},
            qrInput: "",
            currentJob: null,
            elapsedSeconds: 0,
            formattedTimer: "00:00",
            timerRunning: false,
            showBreakageModal: false,
            breakageForm: {
                breakage_category: "glass",
                product_id: "",
                width_mm: 0,
                height_mm: 0,
                quantity: 1,
                cause: "handling",
            },
        });

        this._timerHandle = null;

        onWillStart(async () => {
            await this.loadDashboard();
        });

        onWillUnmount(() => {
            if (this._timerHandle) clearInterval(this._timerHandle);
        });
    }

    async loadDashboard(stationId = false) {
        const data = await this.orm.call("innova.shopfloor.station", "get_kiosk_dashboard_data", [stationId]);
        this.state.stations = data.stations || [];
        this.state.activeStation = data.active_station || {};
        this.state.employees = data.employees || [];
        this.state.selectedOperatorId = this.state.activeStation.active_operator_id || false;
        this.state.workorders = data.workorders || [];
        this.state.breakages = data.breakages || [];
        this.state.kpis = data.kpis || {};
    }

    async selectStation(stationId) {
        await this.loadDashboard(stationId);
    }

    onOperatorChange(ev) {
        this.state.selectedOperatorId = parseInt(ev.target.value || "0", 10) || false;
    }

    onQrKeydown(ev) {
        if (ev.key === "Enter") {
            ev.preventDefault();
            this.scanQrCode();
        }
    }

    async scanQrCode() {
        if (!this.state.qrInput) return;
        const res = await this.orm.call("innova.shopfloor.station", "kiosk_scan_qr_and_resolve", [
            this.state.activeStation.id,
            this.state.qrInput,
            this.state.selectedOperatorId,
        ]);
        if (res.error) {
            this.notification.add(res.error, { type: "danger" });
            return;
        }
        this.state.currentJob = res;
        this.resetTimer();
    }

    async loadWorkorder(wo) {
        this.state.qrInput = `MO:${wo.mo_name}|WO:${wo.id}`;
        await this.scanQrCode();
    }

    resetTimer() {
        if (this._timerHandle) clearInterval(this._timerHandle);
        this.state.elapsedSeconds = 0;
        this.state.formattedTimer = "00:00";
        this.state.timerRunning = false;
    }

    _startClock() {
        if (this._timerHandle) clearInterval(this._timerHandle);
        this.state.timerRunning = true;
        this._timerHandle = setInterval(() => {
            this.state.elapsedSeconds += 1;
            const mins = String(Math.floor(this.state.elapsedSeconds / 60)).padStart(2, "0");
            const secs = String(this.state.elapsedSeconds % 60).padStart(2, "0");
            this.state.formattedTimer = `${mins}:${secs}`;
        }, 1000);
    }

    async startJob() {
        if (!this.state.currentJob) return;
        this._startClock();
        await this.orm.call("innova.shopfloor.station", "kiosk_register_action", [
            this.state.activeStation.id,
            "start",
            this.state.currentJob.scanned_qr,
            this.state.currentJob.mo_id,
            this.state.currentJob.wo_id,
            this.state.currentJob.scheme_id,
            this.state.selectedOperatorId,
            0.0,
        ]);
        this.notification.add("Operación iniciada en estación.", { type: "success" });
    }

    async completeJob() {
        if (!this.state.currentJob) return;
        if (this._timerHandle) clearInterval(this._timerHandle);
        const mins = Number((this.state.elapsedSeconds / 60.0).toFixed(2));
        await this.orm.call("innova.shopfloor.station", "kiosk_register_action", [
            this.state.activeStation.id,
            "done",
            this.state.currentJob.scanned_qr,
            this.state.currentJob.mo_id,
            this.state.currentJob.wo_id,
            this.state.currentJob.scheme_id,
            this.state.selectedOperatorId,
            mins,
        ]);
        this.notification.add(`Etapa completada (${mins} min registrados).`, { type: "success" });
        this.state.currentJob = null;
        this.state.qrInput = "";
        await this.loadDashboard(this.state.activeStation.id);
    }

    openBreakageModal() {
        if (!this.state.currentJob || !this.state.currentJob.mo_id) {
            this.notification.add("Cargue primero una Orden de Fabricación para reportar rotura.", { type: "warning" });
            return;
        }
        const comps = this.state.currentJob.components || [];
        this.state.breakageForm = {
            breakage_category: "glass",
            product_id: comps.length ? comps[0].product_id : "",
            width_mm: this.state.currentJob.width_mm || 0,
            height_mm: this.state.currentJob.height_mm || 0,
            quantity: 1,
            cause: "handling",
        };
        this.state.showBreakageModal = true;
    }

    closeBreakageModal() {
        this.state.showBreakageModal = false;
    }

    async submitUrgentBreakage() {
        const bf = this.state.breakageForm;
        if (!bf.product_id) {
            this.notification.add("Seleccione el componente dañado.", { type: "warning" });
            return;
        }
        const res = await this.orm.call("innova.shopfloor.breakage.ticket", "kiosk_create_urgent_breakage", [{
            station_id: this.state.activeStation.id,
            operator_id: this.state.selectedOperatorId,
            production_id: this.state.currentJob.mo_id,
            scheme_design_id: this.state.currentJob.scheme_id,
            breakage_category: bf.breakage_category,
            product_id: bf.product_id,
            width_mm: bf.width_mm,
            height_mm: bf.height_mm,
            quantity: bf.quantity,
            cause: bf.cause,
        }]);
        this.state.showBreakageModal = false;
        this.notification.add(`Ticket urgente ${res.ticket_name} creado y enviado a re-corte.`, { type: "danger" });
        await this.loadDashboard(this.state.activeStation.id);
    }
}

InnovaShopfloorKiosk.template = "innova_shopfloor_mes_kiosk.ShopfloorKioskTemplate";
registry.category("actions").add("innova_shopfloor_mes_kiosk.ShopfloorKioskAction", InnovaShopfloorKiosk);
