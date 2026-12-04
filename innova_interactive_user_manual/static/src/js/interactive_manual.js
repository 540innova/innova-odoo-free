/** @odoo-module **/

import { Component, markup, onWillStart, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

export class InnovaInteractiveManualClientAction extends Component {
    static template = "innova_interactive_user_manual.InnovaInteractiveManualClientAction";

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.notification = useService("notification");

        this.state = useState({
            installedCount: 0,
            chapters: [],
            activeChapterId: null,
            searchQuery: "",
            roleFilter: "all",
            completedStepCodes: {},
            mobileNavOpen: false,
            isSyncing: false,
            quickQuestion: "",
        });

        onWillStart(async () => {
            await this.loadManualData();
        });
    }

    async loadManualData() {
        const data = await this.orm.call("innova.manual.chapter", "get_interactive_manual_payload", []);
        this.state.installedCount = data.installed_modules_count || 0;
        this.state.chapters = data.chapters || [];
        if (this.state.chapters.length && !this.state.activeChapterId) {
            this.state.activeChapterId = this.state.chapters[0].id;
        }
    }

    get filteredChapters() {
        const q = (this.state.searchQuery || "").trim().toLowerCase();
        const role = this.state.roleFilter || "all";

        return this.state.chapters
            .map((ch) => {
                const matchedTopics = (ch.topics || []).filter((tp) => {
                    const roleOk = role === "all" || tp.target_role === "all" || tp.target_role === role;
                    if (!roleOk) return false;
                    if (!q) return true;
                    const haystack = `${ch.name} ${tp.title} ${tp.module_tech_name} ${tp.formula_notes} ${tp.menu_path} ${tp.how_to_steps_html}`.toLowerCase();
                    return haystack.includes(q);
                });
                return { ...ch, filteredTopics: matchedTopics };
            })
            .filter((ch) => (!q && role === "all") || ch.filteredTopics.length > 0);
    }

    get currentChapter() {
        const list = this.filteredChapters;
        if (!list.length) return null;
        return list.find((c) => c.id === this.state.activeChapterId) || list[0];
    }

    get progressPercent() {
        const total = this.state.chapters.length || 1;
        const done = Object.keys(this.state.completedStepCodes).filter((k) => this.state.completedStepCodes[k]).length;
        return Math.min(100, Math.round((done / total) * 100));
    }

    get semanticAnswerTopics() {
        const qq = (this.state.quickQuestion || "").trim().toLowerCase();
        if (!qq) {
            return this.currentChapter ? this.currentChapter.filteredTopics.slice(0, 3) : [];
        }
        const results = [];
        for (const ch of this.state.chapters) {
            for (const tp of ch.topics || []) {
                const txt = `${ch.name} ${tp.title} ${tp.module_tech_name} ${tp.formula_notes} ${tp.how_to_steps_html}`.toLowerCase();
                if (txt.includes(qq)) {
                    results.push({ ...tp, chapterName: ch.name });
                }
            }
        }
        return results.slice(0, 5);
    }

    toHtml(raw) {
        return markup(raw || "");
    }

    selectChapter(chId) {
        this.state.activeChapterId = chId;
        this.state.mobileNavOpen = false;
    }

    toggleStepCompleted(stepCode) {
        this.state.completedStepCodes[stepCode] = !this.state.completedStepCodes[stepCode];
    }

    toggleMobileNav() {
        this.state.mobileNavOpen = !this.state.mobileNavOpen;
    }

    async syncEcosystemNow() {
        this.state.isSyncing = true;
        try {
            await this.orm.call("innova.manual.chapter", "action_sync_ecosystem_manual", [[]]);
            await this.loadManualData();
            this.notification.add(
                `Manual sincronizado automáticamente con los ${this.state.installedCount} módulos activos del ecosistema.`,
                { type: "success" }
            );
        } finally {
            this.state.isSyncing = false;
        }
    }

    async openOdooAction(actionId) {
        if (!actionId) return;
        await this.action.doAction(actionId);
    }

    async downloadFullPdfManual() {
        await this.action.doAction("innova_interactive_user_manual.action_report_innova_ecosystem_manual");
    }
}

registry.category("actions").add("innova_interactive_manual_action", InnovaInteractiveManualClientAction);
