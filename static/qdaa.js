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
    $('abaDia').hidden = a !== 'dia'; $('abaGrades').hidden = a !== 'grades'; $('abaTabelar').hidden = a !== 'tabelar';
    document.querySelector(`input[name=aba][value=${a}]`).checked = true;
    if (a === 'grades') carregarGrades();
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
        avisar(r.existe ? '' : 'Não há arranchamento neste dia. Preencha em Arranchamento: sem ele os quantitativos ficam zerados.');
        const bc = $('btnCopiarForn');
        bc.hidden = !r.anterior;
        if (r.anterior) bc.textContent = `Copiar de ${dataBR(r.anterior)}`;
        $('lnkMesTodos').href = `/qdaa/dia?mes=${data.slice(0, 7)}`;
        document.querySelectorAll('[data-doc]').forEach(a => { a.href = `/qdaa/dia?data=${data}&docs=${a.dataset.doc}`; });
        desenhar();
    } catch (err) { showToast(err.message, 'error'); }
}

function lista() { return Q.dados ? Q.dados[Q.tipo === 'QR' ? 'qr' : 'subs'] : []; }

function desenhar() {
    const qr = Q.tipo === 'QR';
    $('tbodyGen').innerHTML = lista().map(g => {
        const marcado = g.fornecido !== null && g.fornecido !== undefined;
        const ef = qr
            ? `<input class="input input-qtde in-ef" data-id="${g.id}" inputmode="decimal" value="${g.ef_editado ? fmtIn(g.ef_alim) : ''}" placeholder="${fmtIn(g.ef_padrao)}" aria-label="Ef Alim de ${escapeHTML(g.nome)}">`
            : `<span class="ef-txt" data-id="${g.id}">${fmtIn(g.ef_alim)}</span>`;
        return `<tr data-id="${g.id}" class="${marcado ? 'forn' : ''}">
            <td class="col-sel"><input type="checkbox" class="in-chk" data-id="${g.id}" ${marcado ? 'checked' : ''} aria-label="Fornecido: ${escapeHTML(g.nome)}"></td>
            <td class="text-left"><strong>${escapeHTML(g.nome)}</strong></td>
            <td><input class="input input-qtde in-pc" data-id="${g.id}" inputmode="decimal" value="${fmtIn(g.per_capita)}" aria-label="Per capita de ${escapeHTML(g.nome)}"></td>
            <td>${ef}</td>
            <td class="num" data-cal="${g.id}">${g.per_capita ? fmt(g.qnt_cal) : '-'}</td>
            <td><input class="input input-qtde in-forn" data-id="${g.id}" inputmode="decimal" value="${marcado ? fmtIn(g.fornecido) : ''}" aria-label="Quantidade fornecida de ${escapeHTML(g.nome)}"></td>
            <td class="muted">${escapeHTML(g.unidade)}</td>
            <td class="acoes"><button class="btn btn-ghost btn-sm btn-rem" data-id="${g.id}" title="Retirar da lista" aria-label="Retirar ${escapeHTML(g.nome)} da lista">${ico('trash')}</button></td></tr>`;
    }).join('') || '<tr><td colspan="8" class="muted" style="padding:24px">Nenhum gênero cadastrado.</td></tr>';
    $('qDica').textContent = qr
        ? 'Gêneros de QR: o Ef Alim padrão é o total de etapas completas do dia. Digite um número na coluna Ef Alim para mudar só em uma linha.'
        : 'Marque o que foi fornecido no dia: a quantidade calculada entra em “Qnt forn” e pode ser ajustada. Ef Alim: café (C), (A+J)/2 ou C/2 + (A+J)/4, conforme o gênero.';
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
        g.ef_editado = v !== null; g.ef_alim = v !== null ? v : g.ef_padrao;
        recalcLinha(g);
    } else if (el.classList.contains('in-pc')) {
        g.per_capita = numOuNulo(el.value) || 0; recalcLinha(g);
    }
});
$('tbodyGen').addEventListener('change', async ev => {
    const el = ev.target, g = el.dataset.id ? achar(el.dataset.id) : null;
    if (!g) return;
    if (el.classList.contains('in-chk')) {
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
            g.fornecido = o && o.fornecido !== null ? g.qnt_cal : null;
        });
        Q.sujo = true; desenhar();
        showToast(`Marcações de ${dataBR(Q.anterior)} copiadas, com as quantidades recalculadas. Clique em Salvar.`, 'success');
    } catch (err) { showToast(err.message, 'error'); }
});

$('btnSalvarQ').addEventListener('click', async () => {
    const btn = $('btnSalvarQ'); btn.disabled = true;
    const itens = [...Q.dados.subs, ...Q.dados.qr].map(g => ({
        id: g.id, fornecido: g.fornecido ?? null, ef_alim: g.ef_editado ? g.ef_alim : null,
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
    $('genRegraBox').hidden = Q.tipo === 'QR';
    $('genNome').value = ''; $('genPC').value = ''; $('genUnd').value = 'kg'; $('genErro').hidden = true;
    abrirModal('modalGen');
});
$('genCancelar').addEventListener('click', () => fecharModal('modalGen'));
$('formGen').addEventListener('submit', async ev => {
    ev.preventDefault();
    const e = $('genErro');
    try {
        const r = await enviarJSON('/api/qdaa/generos', 'POST', {
            tipo: Q.tipo, nome: $('genNome').value, per_capita: numOuNulo($('genPC').value) || 0, unidade: $('genUnd').value, regra: $('genRegra').value,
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
    if (['grades', 'tabelar'].includes(a)) { Q.mes = /^\d{4}-\d{2}$/.test(qs.get('mes') || '') ? qs.get('mes') : ''; mostrarAba(a); }
});
