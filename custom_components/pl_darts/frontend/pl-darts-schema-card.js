/*
 * PDC Darts – WK-schema-kaart (custom:pl-darts-schema-card)
 * Hoort bij de integratie ha-pl-darts en wordt door de integratie zelf geladen.
 * Gegevens: sensor.pl_darts_wk_schema (attribuut "rondes"). Respecteert de
 * schakelaar "Spoilervrij" (switch.pl_darts_spoilervrij): dan geen uitslagen.
 *
 * Opzet: tabbladen "Deel 1–4" (elk een kwart van het schema, ronde 1 t/m 4)
 * en "Finales" (kwartfinales, halve finales, finale). Partijen van vandaag
 * krijgen een rode rand. Met dank aan lbogardi/darts-bracket-card voor het idee.
 */
const KAART_VERSIE = "0.6.0";

class PlDartsSchemaCard extends HTMLElement {
  static getStubConfig() {
    return { entity: "sensor.pl_darts_wk_schema" };
  }

  setConfig(config) {
    this._config = {
      entity: "sensor.pl_darts_wk_schema",
      spoiler_entity: "switch.pl_darts_spoilervrij",
      title: null,
      ...config,
    };
    this._tab = null;
    if (!this.shadowRoot) this.attachShadow({ mode: "open" });
  }

  set hass(hass) {
    const st = hass.states[this._config.entity];
    const sp = hass.states[this._config.spoiler_entity];
    const key = JSON.stringify([
      st && st.last_updated, st && st.attributes && st.attributes.spoilervrij,
      sp && sp.state, this._tab, new Date().toDateString(),
    ]);
    this._hass = hass;
    if (key === this._key) return;
    this._key = key;
    this._render();
  }

  getCardSize() {
    return 12;
  }

  getGridOptions() {
    return { columns: "full", rows: "auto", min_rows: 6 };
  }

  /* ---------- gegevens ---------- */

  _tabs(rondes) {
    const byName = Object.fromEntries(rondes.map((r) => [r.ronde, r.partijen]));
    const vroeg = ["Ronde 1", "Ronde 2", "Ronde 3", "Ronde 4"].filter((r) => byName[r]);
    const laat = ["Kwartfinale", "Halve finale", "Finale"].filter((r) => byName[r]);
    const tabs = [];
    if (vroeg.length) {
      for (let d = 0; d < 4; d++) {
        const kolommen = vroeg.map((r) => {
          const p = byName[r];
          const n = Math.ceil(p.length / 4);
          return { ronde: r, partijen: p.slice(d * n, d * n + n) };
        });
        tabs.push({ naam: `Deel ${d + 1}`, kolommen });
      }
    }
    if (laat.length) tabs.push({ naam: "Finales", kolommen: laat.map((r) => ({ ronde: r, partijen: byName[r] })) });
    return tabs;
  }

  _isVandaag(iso) {
    if (!iso) return false;
    return new Date(iso).toDateString() === new Date().toDateString();
  }

  _standaardTab(tabs) {
    const heeftVandaag = tabs.findIndex((t) => t.kolommen.some((k) => k.partijen.some((p) => this._isVandaag(p.start))));
    if (heeftVandaag >= 0) return heeftVandaag;
    // anders: het tabblad met de laatst gespeelde partij
    let best = 0, bestTijd = 0;
    tabs.forEach((t, i) => t.kolommen.forEach((k) => k.partijen.forEach((p) => {
      const tijd = p.status === "finished" ? new Date(p.start).getTime() : 0;
      if (tijd > bestTijd) { bestTijd = tijd; best = i; }
    })));
    return best;
  }

  /* ---------- weergave ---------- */

  _esc(s) {
    return String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  }

  _partij(p, verborgen, eersteRonde) {
    const sets = (p.stand || "").split("–");
    // Spoilervrij: na ronde 1 verraden de namen wie er doorging. Toon dan alleen de
    // partijen van vandaag (wie er vandaag speelt) en verberg de rest.
    const namenWeg = verborgen && !eersteRonde && !this._isVandaag(p.start);
    const rij = (echteNaam, set, nr) => {
      const naam = namenWeg && echteNaam ? null : echteNaam;
      const onbekend = !naam;
      const winnaar = !verborgen && p.winnaar && p.winnaar === naam;
      const verliezer = !verborgen && p.winnaar && naam && p.winnaar !== naam;
      return `<div class="rij ${winnaar ? "win" : ""} ${verliezer ? "uit" : ""}">
        <span class="naam ${onbekend ? "tbd" : ""}">${onbekend ? (namenWeg && echteNaam ? "verborgen" : "nog niet bekend") : this._esc(naam)}</span>
        <span class="set">${verborgen || !p.stand ? "" : this._esc(sets[nr] ?? "")}</span>
      </div>`;
    };
    const d = p.start ? new Date(p.start) : null;
    const wanneer = d ? d.toLocaleDateString("nl-NL", { weekday: "short", day: "numeric", month: "short" }) + " " +
      d.toLocaleTimeString("nl-NL", { hour: "2-digit", minute: "2-digit" }) : "";
    return `<div class="partij ${this._isVandaag(p.start) ? "vandaag" : ""}" title="Partij ${p.nr} · ${this._esc(wanneer)}">
      ${rij(p.speler_1, null, 0)}${rij(p.speler_2, null, 1)}
    </div>`;
  }

  _render() {
    if (!this.shadowRoot || !this._hass) return;
    const st = this._hass.states[this._config.entity];
    const sp = this._hass.states[this._config.spoiler_entity];
    const verborgen = !!(st && st.attributes.spoilervrij) || (sp && sp.state === "on");
    const rondes = (st && st.attributes.rondes) || [];
    const tabs = this._tabs(rondes);
    if (this._tab === null || this._tab >= tabs.length) this._tab = this._standaardTab(tabs);
    const tab = tabs[this._tab];
    const titel = this._config.title || `WK Darts ${st ? st.state : ""}`;
    const kampioen = !verborgen && st && st.attributes.kampioen;

    this.shadowRoot.innerHTML = `
      <style>
        :host { display: block; }
        ha-card { padding: 12px 12px 8px; overflow: hidden; }
        .kop { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; margin: 0 4px 10px; }
        .titel { font-size: 1.15em; font-weight: 700; flex: 1 1 auto; }
        .knop { border: 1px solid var(--divider-color); background: none; color: var(--primary-text-color);
                border-radius: 16px; padding: 4px 12px; font: inherit; font-size: .9em; cursor: pointer; }
        .knop.aan { background: var(--primary-color); color: var(--text-primary-color, #fff); border-color: var(--primary-color); }
        .tabs { display: flex; gap: 6px; overflow-x: auto; margin: 0 4px 10px; scrollbar-width: none; }
        .tabs button { flex: 0 0 auto; }
        .schema { display: flex; gap: 14px; overflow-x: auto; scroll-snap-type: x mandatory; padding: 0 4px 6px; }
        .kolom { flex: 1 0 190px; max-width: 260px; display: flex; flex-direction: column; scroll-snap-align: start; }
        .kolomkop { font-size: .8em; font-weight: 700; text-transform: uppercase; letter-spacing: .04em;
                    color: var(--secondary-text-color); margin-bottom: 6px; }
        .partijen { flex: 1; display: flex; flex-direction: column; justify-content: space-around; gap: 6px; }
        .partij { border: 1px solid var(--divider-color); border-radius: 10px; overflow: hidden;
                  background: var(--secondary-background-color, rgba(127,127,127,.06)); }
        .partij.vandaag { border: 2px solid var(--error-color, #db4437); }
        .rij { display: flex; justify-content: space-between; gap: 6px; padding: 4px 8px; font-size: .9em; }
        .rij + .rij { border-top: 1px solid var(--divider-color); }
        .rij.win { font-weight: 700; color: var(--success-color, #43a047); }
        .rij.uit .naam { opacity: .6; }
        .naam { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
        .naam.tbd { font-style: italic; opacity: .55; }
        .set { font-variant-numeric: tabular-nums; min-width: 1.2em; text-align: right; }
        .leeg, .voet { color: var(--secondary-text-color); font-size: .85em; margin: 6px 4px; }
        .voet a { color: inherit; }
        .kampioen { margin: 4px 4px 10px; font-weight: 700; }
      </style>
      <ha-card>
        <div class="kop">
          <div class="titel">🏆 ${this._esc(titel)}</div>
          ${sp ? `<button class="knop ${verborgen ? "aan" : ""}" id="spoiler">${verborgen ? "🙈 Spoilervrij aan" : "👁 Uitslagen zichtbaar"}</button>` : ""}
        </div>
        ${kampioen ? `<div class="kampioen">🏅 Wereldkampioen: ${this._esc(kampioen)}</div>` : ""}
        ${tabs.length ? `
          <div class="tabs">${tabs.map((t, i) => `<button class="knop ${i === this._tab ? "aan" : ""}" data-tab="${i}">${t.naam}</button>`).join("")}</div>
          <div class="schema">
            ${tab.kolommen.map((k) => `
              <div class="kolom">
                <div class="kolomkop">${this._esc(k.ronde)}</div>
                <div class="partijen">${k.partijen.map((p) => this._partij(p, verborgen, k.ronde === "Ronde 1")).join("")}</div>
              </div>`).join("")}
          </div>
          <div class="voet">Rode rand = vandaag.${verborgen ? " Spoilervrij: uitslagen en wie er doorging zijn verborgen." : ""} Bron: Wikipedia (CC BY-SA) via PDC Darts. Idee: <a href="https://github.com/lbogardi/darts-bracket-card" target="_blank" rel="noopener">lbogardi/darts-bracket-card</a>.</div>
        ` : `<div class="leeg">Het schema verschijnt zodra de loting van het WK bekend is.</div>`}
      </ha-card>`;

    this.shadowRoot.querySelectorAll("[data-tab]").forEach((b) =>
      b.addEventListener("click", () => { this._tab = Number(b.dataset.tab); this._key = null; this._render(); }));
    const knop = this.shadowRoot.getElementById("spoiler");
    if (knop) knop.addEventListener("click", () =>
      this._hass.callService("switch", "toggle", { entity_id: this._config.spoiler_entity }));
  }
}

if (!customElements.get("pl-darts-schema-card")) {
  customElements.define("pl-darts-schema-card", PlDartsSchemaCard);
  window.customCards = window.customCards || [];
  window.customCards.push({
    type: "pl-darts-schema-card",
    name: "PDC Darts – WK-schema",
    description: "Het hele WK als schema per ronde, met uitslagen (of spoilervrij).",
    preview: false,
  });
  console.info(`%c PDC Darts schema-kaart ${KAART_VERSIE} `, "background:#C8102E;color:#fff;border-radius:4px");
}
