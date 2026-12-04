/** @odoo-module **/

import { Component, onWillStart, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

export class InnovaLicenseBanner extends Component {
    static template = "innova_license_client.LicenseBanner";

    setup() {
        this.orm = useService("orm");
        this.state = useState({ show: false, dismissed: false, level: "info", message: "" });
        onWillStart(async () => {
            try {
                const res = await this.orm.call("innova.license.state", "get_banner_status", []);
                if (res && res.show) {
                    this.state.show = true;
                    this.state.level = res.level || "info";
                    this.state.message = res.message || "";
                }
            } catch (_e) {}
        });
    }
}

registry.category("main_components").add("InnovaLicenseBanner", { Component: InnovaLicenseBanner });
