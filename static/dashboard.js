/* Rabit – Dashboard (somente View: desenha o que o servidor calculou). Sem bibliotecas externas. */
(() => {
  "use strict";
  const $ = (s, r = document) => r.querySelector(s);
  const inicial = JSON.parse($("#dados-iniciais").textContent);
  const OPC = inicial.opcoes;
  const estado = { periodo: "SEMANA", categoria: "", dados: inicial.dados, perfil: inicial.perfil, req: 0 };
  const rotuloCat = Object.fromEntries(OPC.categorias.map((c) => [c.valor, c.rotulo]));

  const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const dm = (iso) => { const [, m, d] = iso.split("-"); return `${d}/${m}`; };
  const dmy = (iso) => { const [y, m, d] = iso.split("-"); return `${d}/${m}/${y}`; };
  const pct = (v) => (v == null ? "—" : `${Math.round(v)}%`);
  const plural = (n, s, p) => (n === 1 ? s : p);

  async function api(url, opcoes = {}) {
    const r = await fetch(url, { headers: { "Content-Type": "application/json" }, ...opcoes });
    let corpo = {};
    try { corpo = await r.json(); } catch { /* corpo vazio */ }
    if (!r.ok) throw new Error(corpo.erro || "Não foi possível concluir a operação.");
    return corpo;
  }

  /* ------------------------------------------------------------ filtros */
  function montarFiltros() {
    $("#filtro-periodo").innerHTML = OPC.periodos.map((p) =>
      `<button type="button" data-v="${p.valor}" aria-pressed="${p.valor === estado.periodo}">${esc(p.rotulo)}</button>`).join("");
    $("#filtro-categoria").innerHTML = [{ valor: "", rotulo: "Todas" }, ...OPC.categorias].map((c) =>
      `<button type="button" class="chip" data-v="${c.valor}" aria-pressed="${c.valor === estado.categoria}">${esc(c.rotulo)}</button>`).join("");
  }
  function marcarFiltros() {
    document.querySelectorAll("#filtro-periodo button").forEach((b) => b.setAttribute("aria-pressed", b.dataset.v === estado.periodo));
    document.querySelectorAll("#filtro-categoria button").forEach((b) => b.setAttribute("aria-pressed", b.dataset.v === estado.categoria));
  }
  $("#filtro-periodo").addEventListener("click", (e) => {
    const b = e.target.closest("button"); if (!b || b.dataset.v === estado.periodo) return;
    estado.periodo = b.dataset.v; marcarFiltros(); carregar();
  });
  $("#filtro-categoria").addEventListener("click", (e) => {
    const b = e.target.closest("button"); if (!b || b.dataset.v === estado.categoria) return;
    estado.categoria = b.dataset.v; marcarFiltros(); carregar();
  });

  async function carregar() {
    const id = ++estado.req;
    document.body.classList.add("carregando");
    try {
      const q = new URLSearchParams({ periodo: estado.periodo, categoria: estado.categoria });
      const dados = await api(`/api/dashboard?${q}`);
      if (id !== estado.req) return;                       // ignora respostas antigas
      estado.dados = dados; $("#erro-geral").hidden = true;
      render(dados);
      $("#status").textContent = `Atualizado em ${dados.tempo_ms} ms`;
    } catch (e) {
      if (id !== estado.req) return;
      const caixa = $("#erro-geral"); caixa.textContent = e.message; caixa.hidden = false;
    } finally {
      if (id === estado.req) document.body.classList.remove("carregando");
    }
  }

  /* ------------------------------------------------------------ renderização */
  function render(d) {
    renderAlerta(d); renderKpis(d); renderLinha(d); renderBarras(d); renderCalor(d); renderResumo(d); renderEconomia(d);
  }

  function renderAlerta(d) {
    const el = $("#alerta");
    el.hidden = !d.alerta; if (d.alerta) el.textContent = d.alerta.mensagem;
  }

  function renderKpis(d) {
    $("#v-streak").textContent = d.streak;
    $("#u-streak").textContent = plural(d.streak, "dia", "dias");
    $("#s-streak").innerHTML = d.marco_streak
      ? `<span class="selo-conquista">Conquista · ${d.marco_streak}+ dias</span>` : "dias seguidos de uso";

    const c = d.taxa_conclusao;
    $("#v-taxa").textContent = pct(c.atual);
    if (c.atual == null) $("#s-taxa").textContent = "sem tarefas com prazo neste período";
    else if (c.delta_pontos == null) $("#s-taxa").textContent = `sem dados da ${c.rotulo_comparacao}`;
    else {
      const seta = c.delta_pontos > 0 ? "▲" : c.delta_pontos < 0 ? "▼" : "■";
      $("#s-taxa").textContent = `${seta} ${Math.abs(Math.round(c.delta_pontos))} p.p. vs ${c.rotulo_comparacao} (${pct(c.anterior)})`;
    }

    $("#v-saldo").textContent = d.saldo;
    $("#s-saldo").textContent = `+${d.moedas_ganhas.DIA} ganhas · −${d.moedas_gastas.DIA} gastas hoje`;

    const total = d.metas.length, ok = d.metas.filter((m) => m.concluida).length;
    const media = total ? d.metas.reduce((s, m) => s + m.percentual, 0) / total : 0;
    $("#v-metas").textContent = total ? `${ok}/${total}` : "—";
    $("#b-metas").style.width = `${media}%`;
    $("#b-metas").parentElement.classList.toggle("completo", total > 0 && ok === total);
    $("#s-metas").textContent = total ? `${Math.round(media)}% de progresso médio` : "nenhuma meta cadastrada";
  }

  /* ---- gráfico de linha: constância */
  function renderLinha(d) {
    const s = d.serie_constancia, pts = s.pontos, n = pts.length;
    $("#leg-linha").textContent = s.granularidade === "semana" ? "Tarefas concluídas por semana" : "Tarefas concluídas por dia";
    const W = 640, H = 230, m = { t: 14, r: 14, b: 30, l: 34 };
    const max = Math.max(0, ...pts.map((p) => p.quantidade));
    const yMax = Math.max(4, Math.ceil(max / 2) * 2);
    const x = (i) => m.l + (n <= 1 ? (W - m.l - m.r) / 2 : (i * (W - m.l - m.r)) / (n - 1));
    const y = (v) => H - m.b - (v / yMax) * (H - m.t - m.b);
    let svg = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Linha de ${s.granularidade === "semana" ? "semanas" : "dias"} com tarefas concluídas">`;
    for (const v of [0, yMax / 2, yMax]) {
      svg += `<line class="grade" x1="${m.l}" x2="${W - m.r}" y1="${y(v)}" y2="${y(v)}"/>` +
             `<text class="eixo" x="${m.l - 8}" y="${y(v) + 4}" text-anchor="end">${v}</text>`;
    }
    const passo = Math.max(1, Math.ceil(n / 6));
    pts.forEach((p, i) => { if (i % passo === 0) svg += `<text class="eixo" x="${x(i)}" y="${H - 8}" text-anchor="middle">${dm(p.data)}</text>`; });
    if (n) {
      const linha = pts.map((p, i) => `${i ? "L" : "M"}${x(i).toFixed(1)},${y(p.quantidade).toFixed(1)}`).join("");
      svg += `<path class="area-serie" d="${linha}L${x(n - 1).toFixed(1)},${y(0)}L${x(0).toFixed(1)},${y(0)}Z"/>`;
      svg += `<path class="linha-serie" d="${linha}"/>`;
      const diario = s.granularidade === "dia";
      pts.forEach((p, i) => {
        const dica = s.granularidade === "semana" ? `Semana de ${dm(p.data)}: ${p.quantidade} tarefa(s)` : `${dmy(p.data)}: ${p.quantidade} tarefa(s)`;
        svg += `<circle class="ponto" cx="${x(i).toFixed(1)}" cy="${y(p.quantidade).toFixed(1)}" r="${n > 40 ? 3 : 4}"` +
               ` data-dica="${esc(dica)}" ${diario ? `data-dia="${p.data}" tabindex="0" role="button"` : ""} aria-label="${esc(dica)}"/>`;
      });
    }
    if (max === 0) svg += `<text class="vazio-grafico" x="${W / 2}" y="${H / 2}" text-anchor="middle">Nenhuma tarefa concluída neste filtro</text>`;
    $("#grafico-linha").innerHTML = svg + "</svg>";
  }

  /* ---- barras: desempenho por categoria */
  function renderBarras(d) {
    const lista = d.desempenho_categorias;
    if (!lista.length) { $("#grafico-barras").innerHTML = `<p class="vazio">Sem tarefas concluídas no período.</p>`; return; }
    const max = Math.max(...lista.map((c) => c.concluidas));
    $("#grafico-barras").innerHTML = `<ul class="barras">` + lista.map((c) =>
      `<li><button type="button" class="barra-linha ${estado.categoria === c.categoria ? "sel" : ""}" data-cat="${c.categoria}"` +
      ` data-dica="${esc(rotuloCat[c.categoria])}: ${c.concluidas} concluída(s), ${Math.round(c.percentual_no_prazo)}% no prazo">` +
      `<span class="barra-rotulo">${esc(rotuloCat[c.categoria])}</span>` +
      `<span class="barra-trilho"><i style="width:${(100 * c.concluidas) / max}%"></i></span>` +
      `<span class="barra-valor"><b>${c.concluidas}</b><small>${Math.round(c.percentual_no_prazo)}%</small></span></button></li>`).join("") + `</ul>`;
  }

  /* ---- calendário de calor */
  function renderCalor(d) {
    const cel = d.mapa_calor; if (!cel.length) { $("#grafico-calor").innerHTML = ""; return; }
    const S = 26, G = 6, esq = 40, topo = 24;
    const utc = (iso) => { const [y, m, dd] = iso.split("-").map(Number); return Date.UTC(y, m - 1, dd); };
    const base = utc(cel[0].data), DIA = 86400000;
    const colunas = Math.floor((utc(cel[cel.length - 1].data) - base) / (7 * DIA)) + 1;
    const W = esq + colunas * (S + G), H = topo + 7 * (S + G);
    let svg = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Calendário de atividade das últimas 16 semanas">`;
    ["seg", "", "qua", "", "sex", "", "dom"].forEach((t, r) => { if (t) svg += `<text class="eixo" x="0" y="${topo + r * (S + G) + S - 8}">${t}</text>`; });
    let mesAnt = -1;
    cel.forEach((c) => {
      const t = utc(c.data), col = Math.floor((t - base) / (7 * DIA)), lin = new Date(t).getUTCDay() === 0 ? 6 : new Date(t).getUTCDay() - 1;
      const mes = new Date(t).getUTCMonth();
      if (lin === 0 && mes !== mesAnt) {
        mesAnt = mes;
        svg += `<text class="eixo" x="${esq + col * (S + G)}" y="14">${["jan","fev","mar","abr","mai","jun","jul","ago","set","out","nov","dez"][mes]}</text>`;
      }
      const dica = `${dmy(c.data)}: ${c.quantidade} tarefa(s)`;
      svg += `<rect class="celula n${c.nivel}" x="${esq + col * (S + G)}" y="${topo + lin * (S + G)}" width="${S}" height="${S}"` +
             ` data-dia="${c.data}" data-dica="${esc(dica)}" tabindex="0" role="button" aria-label="${esc(dica)}"/>`;
    });
    $("#grafico-calor").innerHTML = svg + "</svg>";
  }

  /* ---- resumo geral (RNG-4) e ranking */
  function renderResumo(d) {
    const ps = ["DIA", "SEMANA", "MES"], rot = { DIA: "Hoje", SEMANA: "Semana", MES: "Mês" };
    const linha = (nome, mapa, cls = "", pre = "") => `<tr><th scope="row">${nome}</th>` + ps.map((p) => `<td class="${cls}">${pre}${mapa[p]}</td>`).join("") + `</tr>`;
    $("#resumo").innerHTML = `<thead><tr><th></th>${ps.map((p) => `<th scope="col">${rot[p]}</th>`).join("")}</tr></thead><tbody>` +
      linha("Tarefas concluídas", d.tarefas_completadas) + linha("Moedas ganhas", d.moedas_ganhas, "ouro", "+") +
      linha("Moedas gastas", d.moedas_gastas, "", "−") + `</tbody>`;
    const fora = d.tarefas_fora_do_prazo_mes;
    $("#fora-prazo").innerHTML = `Não concluídas no prazo neste mês: <b class="${fora ? "alerta-num" : ""}">${fora}</b>`;
    const max = Math.max(1, ...d.ranking_itens.map((i) => i.quantidade_total));
    $("#ranking").innerHTML = d.ranking_itens.length
      ? d.ranking_itens.map((i, k) => `<li><span class="pos">${k + 1}</span><span class="r-nome">${esc(i.emoji)} ${esc(i.nome_item)}</span><b>${i.quantidade_total}</b></li>`).join("")
      : `<li class="vazio" style="display:block">Nenhum item comprado ainda.</li>`;
    void max;
  }

  /* ---- economia (somente Administrador) */
  function renderEconomia(d) {
    const sec = $("#economia"), e = d.economia;
    sec.hidden = !e; if (!e) return;
    $("#e-saldo").textContent = e.saldo; $("#e-ganho-total").textContent = `+${e.ganho_total}`; $("#e-gasto-total").textContent = `−${e.gasto_total}`;
    const rotulo = OPC.rotulos_periodo[d.filtro.periodo];
    $("#e-rot-periodo").textContent = `Ganho − gasto · ${rotulo}`;
    const liquido = e.ganho_periodo - e.gasto_periodo; $("#e-periodo").textContent = `${liquido > 0 ? "+" : ""}${liquido}`;
    $("#e-itens").innerHTML = e.itens.length
      ? e.itens.map((i) => `<tr><td>${esc(i.emoji)} ${esc(i.nome_item)}</td><td>${i.quantidade_total}</td><td class="ouro">${i.valor_total}</td></tr>`).join("")
      : `<tr><td colspan="3" class="vazio">Sem compras registradas.</td></tr>`;
  }

  $("#form-saldo").addEventListener("submit", async (ev) => {
    ev.preventDefault();
    const msg = $("#msg-saldo"); msg.classList.remove("erro");
    try {
      const r = await api("/api/economia/saldo", { method: "POST", body: JSON.stringify({ valor: $("#in-saldo").value }) });
      msg.textContent = `Saldo atualizado para ${r.saldo} moedas.`; $("#in-saldo").value = ""; carregar();
    } catch (e) { msg.classList.add("erro"); msg.textContent = e.message; }
  });

  /* ------------------------------------------------------------ detalhamento sob demanda */
  const gaveta = $("#gaveta"), veu = $("#veu"); let gatilho = null;
  function fecharGaveta() {
    gaveta.classList.remove("aberta"); gaveta.setAttribute("aria-hidden", "true"); veu.hidden = true;
    if (gatilho) gatilho.focus();
  }
  async function abrirDetalhe(tipo, ref, origem) {
    gatilho = origem || null;
    gaveta.classList.add("aberta"); gaveta.setAttribute("aria-hidden", "false"); veu.hidden = false;
    $("#g-titulo").textContent = "Carregando…"; $("#g-corpo").innerHTML = ""; $("#g-fechar").focus();
    try {
      const q = new URLSearchParams({ tipo, periodo: estado.periodo, categoria: estado.categoria });
      if (ref) q.set("ref", ref);
      const det = await api(`/api/detalhe?${q}`);
      $("#g-titulo").textContent = det.titulo;
      const classe = (v) => (/^\+/.test(v) ? "val-ganho" : v === "no prazo" || v.endsWith("✓") ? "val-ok" : v === "com atraso" ? "val-atraso" : "");
      $("#g-corpo").innerHTML =
        (det.resumo.length ? `<dl class="resumo-det">${det.resumo.map(([k, v]) => `<dt>${esc(k)}</dt><dd>${esc(v)}</dd>`).join("")}</dl>` : "") +
        (det.linhas.length
          ? `<ul class="linhas">${det.linhas.map((l) => `<li><span class="l-tit">${esc(l.titulo)}</span><span class="l-sub">${esc(l.subtitulo)}</span>` +
              `${l.valor ? `<span class="l-val ${classe(l.valor)}">${esc(l.valor)}</span>` : ""}</li>`).join("")}</ul>`
          : `<p class="vazio">${esc(det.vazio)}</p>`);
    } catch (e) { $("#g-titulo").textContent = "Não foi possível carregar"; $("#g-corpo").innerHTML = `<p class="vazio">${esc(e.message)}</p>`; }
  }
  $("#g-fechar").addEventListener("click", fecharGaveta);
  veu.addEventListener("click", fecharGaveta);
  document.addEventListener("keydown", (e) => { if (e.key === "Escape" && gaveta.classList.contains("aberta")) fecharGaveta(); });

  document.addEventListener("click", (e) => {
    const kpi = e.target.closest(".kpi"); if (kpi) return abrirDetalhe(kpi.dataset.detalhe, null, kpi);
    const dia = e.target.closest("[data-dia]"); if (dia) return abrirDetalhe("dia", dia.dataset.dia, null);
    const cat = e.target.closest(".barra-linha"); if (cat) return abrirDetalhe("categoria", cat.dataset.cat, cat);
  });
  document.addEventListener("keydown", (e) => {
    if ((e.key === "Enter" || e.key === " ") && e.target.matches("[data-dia]")) { e.preventDefault(); abrirDetalhe("dia", e.target.dataset.dia, e.target); }
  });

  /* ---- dica flutuante (hover/foco) */
  const dica = $("#dica");
  document.addEventListener("mouseover", (e) => {
    const alvo = e.target.closest("[data-dica]"); if (!alvo) { dica.hidden = true; return; }
    dica.textContent = alvo.dataset.dica; dica.hidden = false;
  });
  document.addEventListener("mousemove", (e) => { if (!dica.hidden) { dica.style.left = `${e.clientX + 14}px`; dica.style.top = `${e.clientY + 16}px`; } });
  document.addEventListener("mouseleave", () => { dica.hidden = true; });

  /* ------------------------------------------------------------ perfil ativo e PIN */
  function renderPerfil() {
    const adm = estado.perfil.administrador;
    $("#perfil").dataset.admin = String(adm);
    $("#perfil-nome").textContent = estado.perfil.rotulo;
    $("#perfil-avatar").textContent = adm ? "A" : "U";
    $("#btn-perfil").textContent = adm ? "Voltar para Usuário" : "Alternar para Administrador";
    $("#faixa-admin").hidden = !adm;
  }
  $("#btn-perfil").addEventListener("click", async () => {
    if (estado.perfil.administrador) {
      try { estado.perfil = await api("/api/perfil/usuario", { method: "POST" }); renderPerfil(); carregar(); } catch (e) { alert(e.message); }
    } else if (estado.perfil.pin_definido) { $("#erro-pin").textContent = ""; $("#in-pin").value = ""; $("#dlg-pin").showModal(); $("#in-pin").focus(); }
    else { $("#erro-criar").textContent = ""; $("#dlg-criar").showModal(); $("#c-pin").focus(); }
  });
  document.querySelectorAll("[data-fechar]").forEach((b) => b.addEventListener("click", () => b.closest("dialog").close()));

  $("#form-pin").addEventListener("submit", async (ev) => {
    ev.preventDefault();
    try {
      estado.perfil = await api("/api/perfil/administrador", { method: "POST", body: JSON.stringify({ pin: $("#in-pin").value }) });
      $("#dlg-pin").close(); renderPerfil(); carregar();
    } catch (e) { $("#erro-pin").textContent = e.message; $("#in-pin").value = ""; $("#in-pin").focus(); }
  });

  $("#form-criar").addEventListener("submit", async (ev) => {
    ev.preventDefault();
    const pin = $("#c-pin").value;
    try {
      await api("/api/pin", { method: "POST", body: JSON.stringify({ pin, pergunta: $("#c-pergunta").value, resposta: $("#c-resposta").value }) });
      estado.perfil = await api("/api/perfil/administrador", { method: "POST", body: JSON.stringify({ pin }) });
      $("#dlg-criar").close(); renderPerfil(); carregar();
    } catch (e) { $("#erro-criar").textContent = e.message; }
  });

  /* ------------------------------------------------------------ início (dados já vêm na página) */
  montarFiltros(); renderPerfil(); render(estado.dados);
  $("#status").textContent = `Carregado em ${estado.dados.tempo_ms} ms`;
})();
