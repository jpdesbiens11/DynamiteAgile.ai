/* Exploration (0.60.150, D-O-159): the ITB subsidy in the « Synthèse » -- its settings (amount in US$, rate of 1 US$,
   share of each partner country) and the balance of each partner (modules/exploration/itb.py computes it): the ITB
   in US$ (source) and converted, then the cost of the partner with its reserve, all in the plan's currency (CAN$),
   balance included. A negative balance is what the partner must pay, or have subsidised, outside the ITB. */
(function () {
  "use strict";

  const { el } = DA;
  const EX = DA.exploration;

  const label = (cur) => (cur === "CAD" ? "CAN$" : cur === "USD" ? "US$" : cur);
  const plain = (v) => Number(v || 0).toLocaleString("fr-CA", { maximumFractionDigits: 0 });
  const usd = (v) => plain(v) + " US$";
  const local = (v, cur) => plain(v) + " " + label(cur);
  const pct = (v) => Number(v || 0).toLocaleString("fr-CA", { maximumFractionDigits: 2 }) + " %";

  /* the « ITB — subvention » box of the settings form: {node, values()} */
  function fields(data, input) {
    const s = data.settings, cur = s.currency;
    const total = input("itb_usd", s.itb_usd || 0, { min: 0, step: "1000", "aria-label": "ITB (US$)" });
    const rate = input("usd_rate", s.usd_rate, { min: 0, step: "0.0001", "aria-label": "1 US$ en " + label(cur) });
    const split = s.itb_split || {};
    const used = [...new Set(data.tasks.flatMap((t) => EX.list(t.country)).concat(Object.keys(split)))].filter(Boolean);
    const shares = used.map((code) => ({ code, node: input("itb_" + code, split[code] ?? "", { min: 0, max: 100, step: "0.5",
      placeholder: "0", "aria-label": "Part ITB " + EX.countryName(data, code) + " (%)" }) }));
    const sum = el("span", { class: "ex-itb-sum muted", role: "status" });
    const tally = () => {
      const all = shares.reduce((a, r) => a + (Number(String(r.node.value).replace(",", ".")) || 0), 0);
      sum.textContent = "Réparti : " + pct(all) + (all > 100 ? " — 100 % au plus" : all < 100 && Number(total.value) ? " — " + pct(100 - all) + " non réparti" : "");
      sum.classList.toggle("is-bad", all > 100);
    };
    shares.forEach((r) => r.node.addEventListener("input", tally));
    total.addEventListener("input", tally);
    tally();
    const lab = (text, node, hint) => { const f = DA.field(text, node); f.classList.add("ex-set"); if (hint) f.title = hint; return f; };
    const node = el("fieldset", { class: "ex-set-box ex-set-itb", "data-new": "0.60.150-itb" },
      el("legend", null, "ITB — subvention"),
      el("div", { class: "ex-set-row" },
        lab("ITB total (US$)", total, "Montant de l'ITB dans sa devise source, le dollar américain"),
        lab("1 US$ = (" + label(cur) + ")", rate, "Taux de conversion de l'ITB vers la devise du plan"),
        shares.map((r) => lab(el("span", { class: "ex-rate-label" }, EX.flag(r.code, EX.countryName(data, r.code)), " ITB " + r.code + " (%)"),
          r.node, "Part de l'ITB qui revient à " + EX.countryName(data, r.code) + " (100 % en tout au plus)"))),
      shares.length ? sum : el("span", { class: "muted ex-itb-sum" }, "Donnez un pays aux tasks pour répartir l'ITB."));
    return { node, values: () => ({ itb_usd: total.value, usd_rate: rate.value,
      itb_split: Object.fromEntries(shares.map((r) => [r.code, r.node.value])) }) };
  }

  /* the bilan: three tiles, then one line per partner, the ITB left unallocated and the total */
  function group(data, tile) {
    const sm = data.summary || {}, s = data.settings || {}, cur = s.currency;
    const b = sm.itb;
    if (!b || (!b.set && !b.partners.length)) return null;
    const neg = b.balance < 0;
    const money = (v) => local(v, cur);
    const balanceCell = (v, on) => el("td", { class: "num ex-itb-bal" + (on && v < 0 ? " is-neg" : on && v > 0 ? " is-pos" : "") },
      on ? money(v) : "—", on && v < 0 ? el("small", null, "à payer ou subventionner hors ITB") : null);
    const head = ["Partenaire", "Part ITB", "ITB (US$)", "ITB (" + label(cur) + ")", "Coût RH", "Non-RH", "Réserve", "Coût avec réserve", "Balance (" + label(cur) + ")"];
    const rows = b.partners.map((p) => el("tr", null,
      el("td", null, p.code ? EX.flag(p.code, p.label) : null, " " + (p.label || "Sans pays")),
      el("td", { class: "num" }, p.pct ? pct(p.pct) : "—"), el("td", { class: "num" }, p.usd ? plain(p.usd) : "—"),
      el("td", { class: "num" }, p.cad ? plain(p.cad) : "—"), el("td", { class: "num" }, plain(p.cost)),
      el("td", { class: "num" }, plain(p.non_hr)), el("td", { class: "num" }, plain(p.reserve)),
      el("td", { class: "num" }, plain(p.with_reserve)), balanceCell(p.balance, b.set)));
    if (b.unallocated_pct > 0) {
      rows.push(el("tr", { class: "ex-itb-free" }, el("td", null, "ITB non réparti"), el("td", { class: "num" }, pct(b.unallocated_pct)),
        el("td", { class: "num" }, plain(b.unallocated_usd)), el("td", { class: "num" }, plain(b.unallocated_cad)),
        el("td", { colspan: 4 }), balanceCell(b.unallocated_cad, true)));
    }
    const sumOf = (k) => b.partners.reduce((a, p) => a + (p[k] || 0), 0);
    rows.push(el("tr", { class: "ex-itb-total" }, el("td", null, "Programme"), el("td", { class: "num" }, b.usd ? "100 %" : "—"),
      el("td", { class: "num" }, plain(b.usd)), el("td", { class: "num" }, plain(b.cad)), el("td", { class: "num" }, plain(sumOf("cost"))),
      el("td", { class: "num" }, plain(sumOf("non_hr"))), el("td", { class: "num" }, plain(sumOf("reserve"))),
      el("td", { class: "num" }, plain(b.cost)), balanceCell(b.balance, b.set)));
    return el("div", { class: "ex-kpi-group ex-span", "data-new": "0.60.150-itb-bilan" },
      el("h3", { class: "ex-kpi-head" }, "ITB — subvention et bilan par partenaire"),
      el("div", { class: "ex-kpis" },
        tile("ITB (source)", b.set ? usd(b.usd) : "—", b.set ? "1 US$ = " + String(b.rate).replace(".", ",") + " " + label(cur) : "Saisissez l'ITB dans les réglages"),
        tile("ITB converti", b.set ? money(b.cad) : "—", b.set ? "réparti : " + pct(b.allocated_pct) : null),
        tile("Coût total avec contingence", money(b.cost), "RH + non-RH + réserve"),
        tile("Balance du programme", b.set ? money(b.balance) : "—", b.set ? (neg ? "à payer ou subventionner hors ITB" : "couvert par l'ITB") : null,
          b.set ? (neg ? "ex-kpi-neg" : "ex-kpi-main") : null)),
      el("div", { class: "table-wrap ex-itb-wrap" }, el("table", { class: "data ex-itb-table" },
        el("thead", null, el("tr", null, head.map((h, i) => el("th", { class: i ? "num" : null }, h)))),
        el("tbody", null, rows))),
      el("p", { class: "muted ex-itb-note" }, "Balance = ITB converti − coût avec réserve (RH + non-RH + contingence coût de " +
        pct(s.cost_contingency_pct) + "). Montants d'ITB en US$ (source) puis en " + label(cur) + " ; tout le reste en " + label(cur) + "."));
  }

  /* the chip of the folded Synthèse */
  function chip(data) {
    const b = (data.summary || {}).itb;
    if (!b || !b.set) return null;
    return el("span", { class: "ex-chip" + (b.balance < 0 ? " ex-chip-late" : ""), title: "Balance ITB du programme" },
      "Balance ITB " + local(b.balance, data.settings.currency));
  }

  EX.itb = { fields, group, chip, label };
})();
