/** @odoo-module **/

import { jsonrpc } from "@web/core/network/rpc_service";

function initB2bDealerConfigurator() {
    const editor = document.getElementById("b2bLineEditor");
    if (!editor) return;

    const lineId = parseInt(editor.dataset.lineId || "0", 10);
    if (!lineId) return;

    const inputs = editor.querySelectorAll(".b2b-input");
    inputs.forEach((el) => {
        el.addEventListener("change", async () => {
            const payload = {};
            inputs.forEach((inp) => {
                payload[inp.dataset.field] = inp.value;
            });
            try {
                const res = await jsonrpc("/my/carpentry-configurator/api/recalc_line", {
                    line_id: lineId,
                    payload: payload,
                });
                if (res && res.ok) {
                    const svgBox = document.getElementById("b2bSvgContainer");
                    if (svgBox && res.svg) {
                        svgBox.innerHTML = `<div class="w-100 text-center">${res.svg}</div>`;
                    }
                    const sym = res.currency_symbol || "Bs";
                    const fUnit = document.getElementById("b2bLineFactoryUnit");
                    const rUnit = document.getElementById("b2bLineRetailUnit");
                    const qFac = document.getElementById("b2bQuoteFactoryTotal");
                    const qRet = document.getElementById("b2bQuoteRetailTotal");
                    if (fUnit) fUnit.textContent = `${sym} ${Number(res.line_factory_unit).toFixed(2)}`;
                    if (rUnit) rUnit.textContent = `${sym} ${Number(res.line_retail_unit).toFixed(2)}`;
                    if (qFac) qFac.textContent = `${sym} ${Number(res.quote_factory_total).toFixed(2)}`;
                    if (qRet) qRet.textContent = `${sym} ${Number(res.quote_retail_total).toFixed(2)}`;
                }
            } catch (err) {
                console.warn("B2B configurator recalc error:", err);
            }
        });
    });
}

if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initB2bDealerConfigurator);
} else {
    initB2bDealerConfigurator();
}
