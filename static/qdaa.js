// QDAA: mapas do dia (subsistência e QR), grades do mês e quantidade tabelar
const Q = { data: '', tipo: 'SUBS', dados: null, anterior: null, mes: '', sujo: false };
const iso = d => new Date(d.getTime() - d.getTimezoneOffset() * 60000).toISOString().slice(0, 10);
const somaDias = (s, n) => { const d = new Date(s + 'T12:00:00'); d.setDate(d.getDate() + n); return iso(d); };
const fmt = (v, c = 2) => new Intl.NumberFormat('pt-BR', { minimumFractionDigits: c, maximumFractionDigits: c }).format(v);
const fmtIn = v => (v === null || v === undefined || v === '' ? '' : String(Math.round(v * 10000) / 10000).replace('.', ','));
const numOuNulo = v => { const s = String(v ?? '').trim(); return s === '' ? null : parseNumBR(s); };

// ---------- abas
document.querySelectorAll('input[name=aba]').forEach(r => r.addEventListener('change', () => mostrarAba(r.value)));
function mostrarAba(a) {
    $('abaDia').hidden = a !== 'dia'; $('abaGrades').hidden = a !== 'grades'; $('abaTabelar').hidden = a !== 'tabelar'; $('abaEstoque').hidden = a !== 'estoque';
    document.querySelector(`input[name=aba][value=${a}]`).checked = true;
    if (a === 'grades') carregarGrades();
    if (a === 'estoque') carregarEstoque();
}

// ---------- dia
function avisar(msg) { const e = $('qAviso'); e.firstElementChild.textContent = msg || ''; e.hidden = !msg; }

async function carregarDia(data) {
    if (Q.sujo && !confirm('Há alterações não salvas neste dia. Sair mesmo assim?')) { $('qData').value = Q.data; return; }
    Q.data = data; Q.sujo = false;
    $('qData').value = data;
    try {
        const r = await fetchJSON(`/api/qdaa/dia?data=${data}`);
        Q.dados = r; Q.anterior = r.anterior;
        $('qSemana').textContent = r.semana;
        const t = r.tot.refeicoes, c = r.tot.completas;
        $('qResumo').innerHTML = ['cafe', 'almoco', 'jantar', 'ceia'].map(k =>
            `<div class="qdaa-kpi"><span>${{ cafe: 'Café', almoco: 'Almoço', jantar: 'Jantar', ceia: 'Ceia' }[k]}</span><strong>${fmtNum(t[k].total)}</strong></div>`).join('')
            + `<div class="qdaa-kpi destaque"><span>Etapas completas</span><strong>${fmtNum(c.total)}</strong></div>`
            + `<a class="btn btn-secondary btn-sm" href="/arranchamento?data=${data}">Editar arranchamento</a>`;
        document.querySelectorAll('[data-o]').forEach(i => { const v = r.tot.outras[i.dataset.o]; i.value = v ? v : ''; });
        avisar(r.existe ? '' : 'Não há arranchamento neste dia. Preencha em Arranchamento: sem ele os quantitativos ficam zerados.');
        const bc = $('btnCopiarForn');
        bc.hidden = !r.anterior;
        if (r.anterior) bc.textContent = `Copiar de ${dataBR(r.anterior)}`;
        $('lnkMesTodos').href = `/qdaa/dia?mes=${data.slice(0, 7)}`;
        document.querySelectorAll('[data-doc]').forEach(a => { a.href = `/qdaa/dia?data=${data}&docs=${a.dataset.doc}`; });
        desenhar();
    } catch (err) { showToast(err.message, 'error'); }
}

const MEALS = [['C', 'Café', 'cafe'], ['A', 'Almoço', 'almoco'], ['J', 'Jantar', 'jantar'], ['E', 'Ceia', 'ceia']];
/** Mesma conta do servidor: café, almoço+jantar e ceia são ocasiões; a ração se divide entre as usadas. */
function efRef(refs) {
    const us = new Set((refs || '').split(',').filter(Boolean));
    const n = Object.fromEntries(MEALS.map(([k, , c]) => [k, Q.dados.tot.refeicoes[c].total]));
    const grupos = [['C'], ['A', 'J'], ['E']].filter(g => g.some(m => us.has(m)));
    if (!grupos.length) return 0;
    let ef = 0;
    grupos.forEach(g => { const u = g.filter(m => us.has(m)); ef += (1 / grupos.length) * u.reduce((t, m) => t + n[m], 0) / u.length; });
    return Math.round(ef * 10000) / 10000;
}
function chips(g) {
    const us = new Set((g.refeicoes || '').split(',').filter(Boolean));
    return MEALS.map(([k, rot]) => `<label class="chip-ref ${us.has(k) ? 'on' : ''}" title="${rot}"><input type="checkbox" class="in-ref" data-id="${g.id}" data-m="${k}" ${us.has(k) ? 'checked' : ''} aria-label="${rot}: ${escapeHTML(g.nome)}"><span>${k}</span></label>`).join('');
}

function lista() { return Q.dados ? Q.dados[Q.tipo === 'QR' ? 'qr' : 'subs'] : []; }

function desenhar() {
    const qr = Q.tipo === 'QR';
    $('tbodyGen').innerHTML = lista().map(g => {
        const marcado = g.fornecido !== null && g.fornecido !== undefined;
        const ef = `<input class="input input-qtde in-ef" data-id="${g.id}" inputmode="decimal" value="${g.ef_editado ? fmtIn(g.ef_alim) : ''}" placeholder="${fmtIn(g.ef_calc)}" aria-label="Ef Alim de ${escapeHTML(g.nome)}">`;
        return `<tr data-id="${g.id}" class="${marcado ? 'forn' : ''}">
            <td class="col-sel"><input type="checkbox" class="in-chk" data-id="${g.id}" ${marcado ? 'checked' : ''} aria-label="Fornecido: ${escapeHTML(g.nome)}"></td>
            <td class="text-left"><strong>${escapeHTML(g.nome)}</strong></td>
            <td><input class="input input-qtde in-pc" data-id="${g.id}" inputmode="decimal" value="${fmtIn(g.per_capita)}" aria-label="Per capita de ${escapeHTML(g.nome)}"></td>
            <td class="refs">${chips(g)}</td>
            <td>${ef}</td>
            <td class="num" data-cal="${g.id}">${g.per_capita ? fmt(g.qnt_cal) : '-'}</td>
            <td><input class="input input-qtde in-forn" data-id="${g.id}" inputmode="decimal" value="${marcado ? fmtIn(g.fornecido) : ''}" aria-label="Quantidade fornecida de ${escapeHTML(g.nome)}"></td>
            <td class="muted">${escapeHTML(g.unidade)}</td>
            <td class="acoes"><button class="btn btn-ghost btn-sm btn-rem" data-id="${g.id}" title="Retirar da lista" aria-label="Retirar ${escapeHTML(g.nome)} da lista">${ico('trash')}</button></td></tr>`;
    }).join('') || '<tr><td colspan="9" class="muted" style="padding:24px">Nenhum gênero cadastrado.</td></tr>';
    $('qDica').textContent = qr
        ? 'Marque as refeições em que cada gênero foi usado (C = café, A = almoço, J = jantar, E = ceia): o Ef Alim sai dos arranchados dessas refeições. Para forçar outro número, digite na coluna Ef Alim.'
        : 'Marque o que foi fornecido no dia e em quais refeições foi usado (C = café, A = almoço, J = jantar, E = ceia). O Ef Alim sai dos arranchados dessas refeições e a quantidade calculada entra em “Qnt forn”, que pode ser ajustada.';
    contar();
}

function contar() {
    const n = (Q.dados ? [...Q.dados.subs, ...Q.dados.qr] : []).filter(g => g.fornecido !== null && g.fornecido !== undefined).length;
    $('qContaForn').textContent = `${n} ${n === 1 ? 'fornecido' : 'fornecidos'} no dia`;
}

function achar(id) { return [...Q.dados.subs, ...Q.dados.qr].find(g => g.id === +id); }
function recalcLinha(g) {
    g.qnt_cal = Math.round((g.per_capita || 0) * g.ef_alim * 10000) / 10000;
    const td = document.querySelector(`[data-cal="${g.id}"]`);
    if (td) td.textContent = g.per_capita ? fmt(g.qnt_cal) : '-';
}

$('tbodyGen').addEventListener('input', ev => {
    const el = ev.target, g = el.dataset.id ? achar(el.dataset.id) : null;
    if (!g) return;
    Q.sujo = true;
    const tr = el.closest('tr');
    if (el.classList.contains('in-forn')) {
        const v = numOuNulo(el.value);
        g.fornecido = v;
        tr.querySelector('.in-chk').checked = v !== null;
        tr.classList.toggle('forn', v !== null);
        contar();
    } else if (el.classList.contains('in-ef')) {
        const v = numOuNulo(el.value);
        g.ef_editado = v !== null; g.ef_alim = v !== null ? v : g.ef_calc;
        recalcLinha(g);
    } else if (el.classList.contains('in-pc')) {
        g.per_capita = numOuNulo(el.value) || 0; recalcLinha(g);
    }
});
$('tbodyGen').addEventListener('change', async ev => {
    const el = ev.target, g = el.dataset.id ? achar(el.dataset.id) : null;
    if (!g) return;
    if (el.classList.contains('in-ref')) {
        const us = new Set((g.refeicoes || '').split(',').filter(Boolean));
        el.checked ? us.add(el.dataset.m) : us.delete(el.dataset.m);
        g.refeicoes = MEALS.map(m => m[0]).filter(k => us.has(k)).join(',');
        g.ef_calc = efRef(g.refeicoes);
        if (!g.ef_editado) g.ef_alim = g.ef_calc;
        const tr = el.closest('tr');
        el.closest('.chip-ref').classList.toggle('on', el.checked);
        tr.querySelector('.in-ef').placeholder = fmtIn(g.ef_calc);
        recalcLinha(g);
        if (tr.querySelector('.in-chk').checked) { g.fornecido = g.qnt_cal; tr.querySelector('.in-forn').value = fmtIn(g.qnt_cal); }
        Q.sujo = true;
    } else if (el.classList.contains('in-chk')) {
        const tr = el.closest('tr'), campo = tr.querySelector('.in-forn');
        g.fornecido = el.checked ? g.qnt_cal : null;
        campo.value = el.checked ? fmtIn(g.qnt_cal) : '';
        tr.classList.toggle('forn', el.checked);
        Q.sujo = true; contar();
    } else if (el.classList.contains('in-pc')) {
        try {
            const r = await enviarJSON(`/api/qdaa/generos/${g.id}`, 'PUT', { per_capita: g.per_capita });
            if (!r.ok) showToast(r.error, 'error'); else showToast('Per capita atualizado (vale para todos os dias).', 'success');
        } catch (err) { showToast(err.message, 'error'); }
    }
});
$('tbodyGen').addEventListener('click', async ev => {
    const b = ev.target.closest('.btn-rem');
    if (!b) return;
    const g = achar(b.dataset.id);
    if (!confirm(`Retirar “${g.nome}” da lista? Os documentos antigos deixam de mostrá-lo.`)) return;
    try {
        const r = await enviarJSON(`/api/qdaa/generos/${g.id}`, 'DELETE');
        if (!r.ok) { showToast(r.error, 'error'); return; }
        Q.sujo = false; await carregarDia(Q.data);
    } catch (err) { showToast(err.message, 'error'); }
});

document.querySelectorAll('input[name=tipo]').forEach(r => r.addEventListener('change', () => { Q.tipo = r.value; desenhar(); }));
$('diaAnt').addEventListener('click', () => carregarDia(somaDias(Q.data, -1)));
$('diaProx').addEventListener('click', () => carregarDia(somaDias(Q.data, 1)));
$('diaHoje').addEventListener('click', () => carregarDia(iso(new Date())));
$('qData').addEventListener('change', () => { if ($('qData').value) carregarDia($('qData').value); });

$('btnLimparForn').addEventListener('click', () => {
    [...Q.dados.subs, ...Q.dados.qr].forEach(g => { g.fornecido = null; });
    Q.sujo = true; desenhar();
});
$('btnCopiarForn').addEventListener('click', async () => {
    try {
        const r = await fetchJSON(`/api/qdaa/dia?data=${Q.anterior}`);
        const por = new Map([...r.subs, ...r.qr].map(g => [g.id, g]));
        [...Q.dados.subs, ...Q.dados.qr].forEach(g => {
            const o = por.get(g.id);
            if (o) { g.refeicoes = o.refeicoes; g.ef_calc = efRef(g.refeicoes); g.ef_editado = o.ef_editado; g.ef_alim = o.ef_editado ? o.ef_alim : g.ef_calc; g.qnt_cal = Math.round((g.per_capita || 0) * g.ef_alim * 10000) / 10000; }
            g.fornecido = o && o.fornecido !== null ? g.qnt_cal : null;
        });
        Q.sujo = true; desenhar();
        showToast(`Marcações de ${dataBR(Q.anterior)} copiadas, com as quantidades recalculadas. Clique em Salvar.`, 'success');
    } catch (err) { showToast(err.message, 'error'); }
});

$('btnSalvarQ').addEventListener('click', async () => {
    const btn = $('btnSalvarQ'); btn.disabled = true;
    const itens = [...Q.dados.subs, ...Q.dados.qr].map(g => ({
        id: g.id, fornecido: g.fornecido ?? null, ef_alim: g.ef_editado ? g.ef_alim : null, refeicoes: g.refeicoes,
    }));
    try {
        const r = await enviarJSON('/api/qdaa/dia', 'PUT', { data: Q.data, itens });
        if (!r.ok) { showToast(r.error, 'error'); return; }
        Q.sujo = false;
        showToast('Mapas do dia salvos.', 'success');
        await carregarDia(Q.data);
    } catch (err) { showToast(err.message, 'error'); }
    finally { btn.disabled = false; }
});
window.addEventListener('beforeunload', e => { if (Q.sujo) { e.preventDefault(); e.returnValue = ''; } });

// ---------- novo gênero
$('btnNovoGen').addEventListener('click', () => {
    $('genTitulo').textContent = Q.tipo === 'QR' ? 'Novo gênero de QR' : 'Novo gênero de subsistência';
    document.querySelectorAll('.gen-ref').forEach(c => { c.checked = ['A', 'J'].includes(c.value); });
    $('genNome').value = ''; $('genPC').value = ''; $('genUnd').value = 'kg'; $('genErro').hidden = true;
    abrirModal('modalGen');
});
$('genCancelar').addEventListener('click', () => fecharModal('modalGen'));
$('formGen').addEventListener('submit', async ev => {
    ev.preventDefault();
    const e = $('genErro');
    try {
        const r = await enviarJSON('/api/qdaa/generos', 'POST', {
            tipo: Q.tipo, nome: $('genNome').value, per_capita: numOuNulo($('genPC').value) || 0, unidade: $('genUnd').value, refeicoes: [...document.querySelectorAll('.gen-ref:checked')].map(c => c.value).join(','),
        });
        if (!r.ok) { e.firstElementChild.textContent = r.error; e.hidden = false; return; }
        fecharModal('modalGen'); Q.sujo = false; showToast('Gênero adicionado.', 'success'); await carregarDia(Q.data);
    } catch (err) { e.firstElementChild.textContent = err.message; e.hidden = false; }
});

// ---------- grades
async function carregarGrades(mes) {
    Q.mes = mes || Q.mes || Q.data.slice(0, 7);
    $('lnkGrades').href = `/qdaa/grades?mes=${Q.mes}`;
    try {
        const [m, c] = await Promise.all([fetchJSON(`/api/arranchamento/mes?mes=${Q.mes}`), fetchJSON('/api/qdaa/config')]);
        $('gMesRot').textContent = m.rotulo.charAt(0).toUpperCase() + m.rotulo.slice(1);
        $('gPreench').textContent = `${m.preenchidos} ${m.preenchidos === 1 ? 'dia preenchido' : 'dias preenchidos'}`;
        $('valRR').value = c.config.val_rr; $('valQR').value = c.config.val_qr;
    } catch (err) { showToast(err.message, 'error'); }
}
$('gMesAnt').addEventListener('click', () => carregarGrades(somaDias(Q.mes + '-01', -1).slice(0, 7)));
$('gMesProx').addEventListener('click', () => carregarGrades(somaDias(Q.mes + '-28', 5).slice(0, 7)));
$('btnValores').addEventListener('click', async () => {
    try {
        const r = await enviarJSON('/api/qdaa/config', 'PUT', { val_rr: numOuNulo($('valRR').value) ?? 0, val_qr: numOuNulo($('valQR').value) ?? 0 });
        if (!r.ok) { showToast(r.error, 'error'); return; }
        $('valRR').value = r.config.val_rr; $('valQR').value = r.config.val_qr;
        showToast('Valores unitários salvos.', 'success');
    } catch (err) { showToast(err.message, 'error'); }
});

// ---------- tabelar
$('tabBusca').addEventListener('input', () => {
    const q = $('tabBusca').value.trim().toLowerCase(); let n = 0;
    document.querySelectorAll('#tblTab tbody tr').forEach(tr => {
        const ok = !q || tr.textContent.toLowerCase().includes(q);
        tr.hidden = !ok; if (ok) n++;
    });
    $('tabConta').textContent = `${n} ${n === 1 ? 'linha' : 'linhas'}`;
});

// ---------- início
const qs = new URLSearchParams(location.search);
const dIni = /^\d{4}-\d{2}-\d{2}$/.test(qs.get('data') || '') ? qs.get('data') : iso(new Date());
carregarDia(dIni).then(() => {
    const a = qs.get('aba');
    if (['grades', 'tabelar', 'estoque'].includes(a)) { Q.mes = /^\d{4}-\d{2}$/.test(qs.get('mes') || '') ? qs.get('mes') : ''; mostrarAba(a); }
});


// ================= ESTOQUE DO MÊS =================
const E = { mes: '', d: null };
const f2 = v => fmt(v ?? 0, 2);

async function carregarEstoque(mes) {
    E.mes = mes || E.mes || Q.mes || Q.data.slice(0, 7);
    Q.mes = E.mes;
    document.querySelectorAll('[data-edoc]').forEach(a => { a.href = `/qdaa/estoque?mes=${E.mes}&docs=${a.dataset.edoc}`; });
    try {
        const d = await fetchJSON(`/api/qdaa/estoque?mes=${E.mes}`);
        E.d = d;
        $('eMesRot').textContent = d.rotulo.charAt(0).toUpperCase() + d.rotulo.slice(1);
        $('tbodyEst').innerHTML = d.itens.map(i => `<tr>
            <td class="text-left"><strong>${escapeHTML(i.nome)}</strong><span class="forn-sub">${escapeHTML(i.grupo || '')}</span></td>
            <td class="muted">${escapeHTML(i.unidade)}</td>
            <td><input class="input input-qtde in-saldo" data-id="${i.id}" inputmode="decimal" value="${i.saldo_ant ? fmtIn(i.saldo_ant) : ''}" placeholder="0" aria-label="Saldo anterior de ${escapeHTML(i.nome)}"></td>
            <td class="num">${i.recebido ? f2(i.recebido) : '–'}</td><td class="num">${i.consumo ? f2(i.consumo) : '–'}</td><td class="num">${i.outros ? f2(i.outros) : '–'}</td>
            <td class="num"><strong class="${i.existente < 0 ? 'text-red' : ''}">${f2(i.existente)}</strong></td></tr>`).join('');
        $('listaGuias').innerHTML = d.guias.map(g => `<div class="li"><div><strong>GF ${escapeHTML(g.nr)}</strong> · ${dataBR(g.data)}
            <small>${g.itens.map(x => `${escapeHTML(x.nome)} ${f2(x.qtd)} ${escapeHTML(x.unidade)}`).join(' · ')}</small></div>
            <button class="btn btn-ghost btn-sm" data-del-guia="${g.id}" aria-label="Excluir guia ${escapeHTML(g.nr)}">${ico('trash')}</button></div>`).join('') || '<p class="muted small">Nenhuma guia neste mês.</p>';
        $('listaOutros').innerHTML = d.outros.map(o => `<div class="li"><div><strong>${escapeHTML(o.nome)}</strong> · ${f2(o.qtd)} ${escapeHTML(o.unidade)} · ${dataBR(o.data)}
            <small>${escapeHTML(o.observacoes || '')}</small></div><button class="btn btn-ghost btn-sm" data-del-outro="${o.id}" aria-label="Excluir lançamento">${ico('trash')}</button></div>`).join('') || '<p class="muted small">Nenhum lançamento neste mês.</p>';
        document.querySelectorAll('[data-om]').forEach(i => { i.value = d.om[i.dataset.om] || ''; });
        $('gruposFC').innerHTML = d.grupos.map(g => `<div><label>FC — ${escapeHTML(g.nome)}</label><input class="input in-fc" data-gid="${g.id}" inputmode="decimal" value="${fmtIn(g.fc)}"></div>`).join('');
        const opts = d.itens.map(i => `<option value="${i.id}">${escapeHTML(i.nome)}</option>`).join('');
        $('fichaUma').innerHTML = opts; $('outroGen').innerHTML = opts;
        const atualizaUma = () => { $('lnkUma').href = `/qdaa/estoque?mes=${E.mes}&docs=ficha&genero=${$('fichaUma').value}`; };
        $('fichaUma').onchange = atualizaUma; atualizaUma();
    } catch (err) { showToast(err.message, 'error'); }
}
$('eMesAnt').addEventListener('click', () => carregarEstoque(somaDias(E.mes + '-01', -1).slice(0, 7)));
$('eMesProx').addEventListener('click', () => carregarEstoque(somaDias(E.mes + '-28', 5).slice(0, 7)));

$('btnSalvarSaldo').addEventListener('click', async () => {
    const itens = [...document.querySelectorAll('.in-saldo')].map(i => ({ id: +i.dataset.id, saldo: parseNumBR(i.value) }));
    try {
        const r = await enviarJSON('/api/qdaa/saldo', 'PUT', { mes: E.mes, itens });
        if (!r.ok) { showToast(r.error, 'error'); return; }
        showToast('Saldos salvos.', 'success'); carregarEstoque();
    } catch (err) { showToast(err.message, 'error'); }
});
$('btnTrazer').addEventListener('click', async () => {
    if (!confirm('Substituir os saldos deste mês pelo que sobrou no fim do mês anterior?')) return;
    try {
        const r = await enviarJSON('/api/qdaa/saldo/trazer', 'POST', { mes: E.mes });
        if (!r.ok) { showToast(r.error, 'error'); return; }
        showToast('Saldos trazidos do mês anterior.', 'success'); carregarEstoque();
    } catch (err) { showToast(err.message, 'error'); }
});

// guias
function linhaGuia() {
    const opts = E.d.itens.map(i => `<option value="${i.id}">${escapeHTML(i.nome)}</option>`).join('');
    const tr = document.createElement('tr');
    tr.innerHTML = `<td class="text-left"><select class="input g-gen">${opts}</select></td>
        <td><input class="input input-qtde g-qtd" inputmode="decimal" aria-label="Quantidade"></td>
        <td><input class="input input-qtde g-lote" maxlength="40" aria-label="Lote"></td>
        <td><input type="date" class="input g-val" aria-label="Validade"></td>
        <td><button type="button" class="btn btn-ghost btn-sm g-rem" aria-label="Remover linha">${ico('trash')}</button></td>`;
    $('tbodyGuiaIt').appendChild(tr);
}
$('btnNovaGuia').addEventListener('click', () => {
    $('guiaNr').value = ''; $('guiaObs').value = ''; $('guiaData').value = E.mes === iso(new Date()).slice(0, 7) ? iso(new Date()) : E.mes + '-01';
    $('tbodyGuiaIt').innerHTML = ''; linhaGuia(); linhaGuia(); $('guiaErro').hidden = true;
    abrirModal('modalGuia');
});
$('btnGuiaMais').addEventListener('click', linhaGuia);
$('tbodyGuiaIt').addEventListener('click', ev => { const b = ev.target.closest('.g-rem'); if (b) b.closest('tr').remove(); });
$('guiaCancelar').addEventListener('click', () => fecharModal('modalGuia'));
$('formGuia').addEventListener('submit', async ev => {
    ev.preventDefault();
    const e = $('guiaErro');
    const itens = [...$('tbodyGuiaIt').querySelectorAll('tr')].map(tr => ({
        genero_id: +tr.querySelector('.g-gen').value, qtd: parseNumBR(tr.querySelector('.g-qtd').value),
        lote: tr.querySelector('.g-lote').value, validade: tr.querySelector('.g-val').value,
    })).filter(i => i.qtd > 0);
    try {
        const r = await enviarJSON('/api/qdaa/guias', 'POST', { nr: $('guiaNr').value, data: $('guiaData').value, observacoes: $('guiaObs').value, itens });
        if (!r.ok) { e.firstElementChild.textContent = r.error; e.hidden = false; return; }
        fecharModal('modalGuia'); showToast('Guia registrada.', 'success'); carregarEstoque(($('guiaData').value || '').slice(0, 7) || E.mes);
    } catch (err) { e.firstElementChild.textContent = err.message; e.hidden = false; }
});
$('listaGuias').addEventListener('click', async ev => {
    const b = ev.target.closest('[data-del-guia]'); if (!b) return;
    if (!confirm('Excluir esta guia? As entradas dela saem das fichas.')) return;
    try { const r = await enviarJSON(`/api/qdaa/guias/${b.dataset.delGuia}`, 'DELETE'); if (!r.ok) { showToast(r.error, 'error'); return; } carregarEstoque(); }
    catch (err) { showToast(err.message, 'error'); }
});

// outras saídas
$('btnNovoOutro').addEventListener('click', () => {
    $('outroData').value = E.mes === iso(new Date()).slice(0, 7) ? iso(new Date()) : E.mes + '-01';
    $('outroQtd').value = ''; $('outroObs').value = ''; $('outroErro').hidden = true; abrirModal('modalOutro');
});
$('outroCancelar').addEventListener('click', () => fecharModal('modalOutro'));
$('formOutro').addEventListener('submit', async ev => {
    ev.preventDefault();
    const e = $('outroErro');
    try {
        const r = await enviarJSON('/api/qdaa/outros', 'POST', { data: $('outroData').value, genero_id: +$('outroGen').value, qtd: parseNumBR($('outroQtd').value), observacoes: $('outroObs').value });
        if (!r.ok) { e.firstElementChild.textContent = r.error; e.hidden = false; return; }
        fecharModal('modalOutro'); showToast('Saída lançada.', 'success'); carregarEstoque(($('outroData').value || '').slice(0, 7) || E.mes);
    } catch (err) { e.firstElementChild.textContent = err.message; e.hidden = false; }
});
$('listaOutros').addEventListener('click', async ev => {
    const b = ev.target.closest('[data-del-outro]'); if (!b) return;
    if (!confirm('Excluir este lançamento?')) return;
    try { await enviarJSON(`/api/qdaa/outros/${b.dataset.delOutro}`, 'DELETE'); carregarEstoque(); } catch (err) { showToast(err.message, 'error'); }
});

// dados da OM e FC
$('btnSalvarOM').addEventListener('click', async () => {
    const corpo = {};
    document.querySelectorAll('[data-om]').forEach(i => { corpo[i.dataset.om] = i.value; });
    try {
        const r = await enviarJSON('/api/qdaa/om', 'PUT', corpo);
        if (!r.ok) { showToast(r.error, 'error'); return; }
        for (const i of document.querySelectorAll('.in-fc')) {
            const x = await enviarJSON(`/api/qdaa/grupos/${i.dataset.gid}`, 'PUT', { fc: parseNumBR(i.value) });
            if (!x.ok) { showToast(x.error, 'error'); return; }
        }
        showToast('Dados da OM salvos.', 'success');
    } catch (err) { showToast(err.message, 'error'); }
});

$('btnSalvarOutras').addEventListener('click', async () => {
    const corpo = { data: Q.data };
    document.querySelectorAll('[data-o]').forEach(i => { corpo[i.dataset.o] = i.value === '' ? 0 : Number(i.value); });
    try {
        const r = await enviarJSON('/api/qdaa/outras', 'PUT', corpo);
        if (!r.ok) { showToast(r.error, 'error'); return; }
        showToast('Outras OM e civis salvos.', 'success');
        carregarDia(Q.data);
    } catch (err) { showToast(err.message, 'error'); }
});

// ---------- cardápio -> mapas
$('btnCardapio').addEventListener('click', async () => {
    try {
        const r = await fetchJSON(`/api/qdaa/cardapio?data=${Q.data}`);
        if (!r.tem_cardapio) { showToast('Não há cardápio preenchido para este dia.', 'error'); return; }
        const por = new Map(r.itens.map(i => [i.id, i.refeicoes]));
        [...Q.dados.subs, ...Q.dados.qr].forEach(g => {
            if (por.has(g.id)) {
                g.refeicoes = por.get(g.id); g.ef_calc = efRef(g.refeicoes); g.ef_editado = false; g.ef_alim = g.ef_calc;
                g.qnt_cal = Math.round((g.per_capita || 0) * g.ef_alim * 10000) / 10000; g.fornecido = g.qnt_cal;
            } else { g.fornecido = null; }
        });
        Q.sujo = true; desenhar();
        showToast(`${r.itens.length} gênero(s) marcados pelo cardápio. Confira e clique em Salvar.` + (r.sem_genero.length ? ` Sem gênero cadastrado: ${r.sem_genero.join(', ')}.` : ''), 'success');
    } catch (err) { showToast(err.message, 'error'); }
});
$('btnCardapioMes').addEventListener('click', async () => {
    const mes = Q.data.slice(0, 7);
    if (!confirm('Preencher os mapas de todos os dias deste mês que têm cardápio? As marcações desses dias serão substituídas.')) return;
    try {
        const r = await enviarJSON('/api/qdaa/cardapio/aplicar', 'POST', { mes });
        if (!r.ok) { showToast(r.error, 'error'); return; }
        Q.sujo = false;
        showToast(`${r.dias} dia(s) preenchidos pelo cardápio.` + (r.sem_genero.length ? ` Sem gênero cadastrado: ${r.sem_genero.join(', ')}.` : ''), 'success');
        carregarDia(Q.data);
    } catch (err) { showToast(err.message, 'error'); }
});
