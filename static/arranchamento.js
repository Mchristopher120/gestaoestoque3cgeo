// Arranchamento: quantitativos por refeição (Oficiais, ST/Sgt, Cb/Sd)
const REF = ['cafe', 'almoco', 'jantar', 'ceia'];
const CAT = ['of', 'sgt', 'cb'];
const A = { data: '', anterior: null, mes: '' };

const iso = d => new Date(d.getTime() - d.getTimezoneOffset() * 60000).toISOString().slice(0, 10);
const somaDias = (s, n) => { const d = new Date(s + 'T12:00:00'); d.setDate(d.getDate() + n); return iso(d); };
const campo = (r, c) => document.querySelector(`input[data-ref="${r}"][data-cat="${c}"]`);
const num = v => { const n = parseInt(String(v).replace(/\D/g, ''), 10); return Number.isFinite(n) ? n : 0; };

function lerValores() {
    const v = {};
    REF.forEach(r => { v[r] = {}; CAT.forEach(c => { v[r][c] = num(campo(r, c).value); }); });
    return v;
}

function preencher(reg) {
    REF.forEach(r => CAT.forEach(c => { const n = reg[`${r}_${c}`] || 0; campo(r, c).value = n ? String(n) : ''; }));
    $('arrObs').value = reg.observacoes || '';
    recalcular();
}

function recalcular() {
    const v = lerValores();
    const comp = { of: 0, sgt: 0, cb: 0 };
    REF.forEach(r => {
        document.querySelector(`[data-tot="${r}"]`).textContent = fmtNum(CAT.reduce((s, c) => s + v[r][c], 0));
        CAT.forEach(c => { comp[c] = Math.max(comp[c], v[r][c]); });
    });
    CAT.forEach(c => { document.querySelector(`[data-comp="${c}"]`).textContent = fmtNum(comp[c]); });
    document.querySelector('[data-comp="total"]').textContent = fmtNum(comp.of + comp.sgt + comp.cb);
}

function erroTela(msg) { const e = $('arrErro'); e.firstElementChild.textContent = msg || ''; e.hidden = !msg; }

async function carregarDia(data) {
    A.data = data;
    $('arrData').value = data;
    $('lnkDia').href = `/arranchamento/relatorio?data=${data}`;
    erroTela('');
    try {
        const r = await fetchJSON(`/api/arranchamento?data=${data}`);
        preencher(r.registro);
        A.anterior = r.anterior;
        $('arrSemana').textContent = r.dia_semana;
        const st = $('arrStatus');
        st.className = 'badge ' + (r.existe ? 'ok' : 'neutro');
        st.textContent = r.existe ? 'Preenchido' : 'Sem registro';
        const bc = $('btnCopiar');
        bc.hidden = !r.anterior || r.existe;
        if (r.anterior) bc.textContent = `Copiar de ${dataBR(r.anterior)}`;
    } catch (err) { showToast(err.message, 'error'); }
    marcarLinhaMes();
    const mes = data.slice(0, 7);
    if (mes !== A.mes) carregarMes(mes);
}

async function salvar() {
    erroTela('');
    const btn = $('btnSalvar');
    btn.disabled = true;
    try {
        const r = await enviarJSON('/api/arranchamento', 'PUT', { data: A.data, valores: lerValores(), observacoes: $('arrObs').value });
        if (!r.ok) { erroTela(r.error); return; }
        showToast('Arranchamento salvo.', 'success');
        await carregarDia(A.data);
        await carregarMes(A.data.slice(0, 7));
    } catch (err) { erroTela(err.message); }
    finally { btn.disabled = false; }
}

async function carregarMes(mes) {
    A.mes = mes;
    $('lnkMes').href = `/arranchamento/relatorio?mes=${mes}`;
    try {
        const m = await fetchJSON(`/api/arranchamento/mes?mes=${mes}`);
        $('mesRotulo').textContent = m.rotulo.charAt(0).toUpperCase() + m.rotulo.slice(1);
        $('mesPreench').textContent = `${m.preenchidos} ${m.preenchidos === 1 ? 'dia preenchido' : 'dias preenchidos'}`;
        const cel = (d, r) => d.preenchido ? fmtNum(d.refeicoes[r].total) : '<span class="muted">—</span>';
        $('tbodyMes').innerHTML = m.dias.map(d => `<tr data-dia="${d.data}" class="${d.preenchido ? '' : 'row-vazio'}" tabindex="0">
            <td class="text-left"><strong>${String(d.dia).padStart(2, '0')}</strong> <span class="muted small">${d.semana}</span></td>
            ${REF.map(r => `<td class="num">${cel(d, r)}</td>`).join('')}</tr>`).join('');
        $('tfootMes').innerHTML = `<tr><th class="text-left" scope="row">Soma do mês</th>${REF.map(r => `<td class="num"><strong>${fmtNum(m.soma[r].total)}</strong></td>`).join('')}</tr>`;
        marcarLinhaMes();
    } catch (err) { showToast(err.message, 'error'); }
}

function marcarLinhaMes() {
    document.querySelectorAll('#tbodyMes tr').forEach(tr => tr.classList.toggle('row-sel', tr.dataset.dia === A.data));
}

// ---- eventos
document.querySelectorAll('input[data-ref]').forEach(i => {
    i.addEventListener('input', () => { i.value = i.value.replace(/\D/g, '').slice(0, 5); recalcular(); });
    i.addEventListener('focus', () => i.select());
});
$('arrData').addEventListener('change', () => { if ($('arrData').value) carregarDia($('arrData').value); });
$('diaAnt').addEventListener('click', () => carregarDia(somaDias(A.data, -1)));
$('diaProx').addEventListener('click', () => carregarDia(somaDias(A.data, 1)));
$('diaHoje').addEventListener('click', () => carregarDia(iso(new Date())));
$('btnSalvar').addEventListener('click', salvar);
$('btnCafe').addEventListener('click', () => {
    REF.slice(1).forEach(r => CAT.forEach(c => { campo(r, c).value = campo('cafe', c).value; }));
    recalcular();
});
$('btnCopiar').addEventListener('click', async () => {
    try {
        const r = await fetchJSON(`/api/arranchamento?data=${A.anterior}`);
        const obs = $('arrObs').value;
        preencher(r.registro); $('arrObs').value = obs;
        showToast(`Valores de ${dataBR(A.anterior)} copiados. Confira e clique em Salvar.`, 'success');
    } catch (err) { showToast(err.message, 'error'); }
});
$('btnLimpar').addEventListener('click', async () => {
    if (!confirm(`Apagar o arranchamento de ${dataBR(A.data)}?`)) return;
    try {
        await fetchJSON(`/api/arranchamento?data=${A.data}`, { method: 'DELETE' });
        showToast('Arranchamento apagado.', 'success');
        await carregarDia(A.data); await carregarMes(A.mes);
    } catch (err) { showToast(err.message, 'error'); }
});
$('mesAnt').addEventListener('click', () => carregarMes(somaDias(A.mes + '-01', -1).slice(0, 7)));
$('mesProx').addEventListener('click', () => carregarMes(somaDias(A.mes + '-28', 5).slice(0, 7)));
const abrirDiaMes = tr => { if (tr && tr.dataset.dia) { carregarDia(tr.dataset.dia); window.scrollTo({ top: 0, behavior: 'smooth' }); } };
$('tbodyMes').addEventListener('click', ev => abrirDiaMes(ev.target.closest('tr')));
$('tbodyMes').addEventListener('keydown', ev => { if (ev.key === 'Enter') abrirDiaMes(ev.target.closest('tr')); });

// ---- aplicar a vários dias
$('btnPeriodo').addEventListener('click', () => {
    const mes = A.data.slice(0, 7);
    $('perDe').value = mes + '-01';
    const f = new Date(+mes.slice(0, 4), +mes.slice(5, 7), 0);
    $('perAte').value = iso(f);
    $('perErro').hidden = true;
    abrirModal('modalPeriodo');
});
$('perCancelar').addEventListener('click', () => fecharModal('modalPeriodo'));
$('formPeriodo').addEventListener('submit', async ev => {
    ev.preventDefault();
    const dias = [...document.querySelectorAll('input[name="dsem"]:checked')].map(x => +x.value);
    const e = $('perErro');
    if (!dias.length) { e.firstElementChild.textContent = 'Marque ao menos um dia da semana.'; e.hidden = false; return; }
    try {
        const r = await enviarJSON('/api/arranchamento/periodo', 'POST', { de: $('perDe').value, ate: $('perAte').value, dias_semana: dias, valores: lerValores() });
        if (!r.ok) { e.firstElementChild.textContent = r.error; e.hidden = false; return; }
        fecharModal('modalPeriodo');
        showToast(`Aplicado a ${r.dias} dia(s).`, 'success');
        await carregarDia(A.data); await carregarMes(A.mes);
    } catch (err) { e.firstElementChild.textContent = err.message; e.hidden = false; }
});

// ---- assinaturas
const SIG = { sig_local: 'sigLocal', sig_furriel: 'sigFurriel', sig_furriel_funcao: 'sigFurrielF', sig_ccap: 'sigCcap', sig_ccap_funcao: 'sigCcapF', sig_aprov: 'sigAprov', sig_aprov_funcao: 'sigAprovF', sig_fisc: 'sigFisc', sig_fisc_funcao: 'sigFiscF', sig_od: 'sigOd', sig_od_funcao: 'sigOdF' };
async function carregarSig() {
    try {
        const r = await fetchJSON('/api/assinaturas');
        Object.entries(SIG).forEach(([k, id]) => { $(id).value = r.assinaturas[k] || ''; });
    } catch { /* o formulário fica vazio */ }
}
$('btnSig').addEventListener('click', async () => {
    const corpo = {};
    Object.entries(SIG).forEach(([k, id]) => { corpo[k] = $(id).value; });
    try { await enviarJSON('/api/assinaturas', 'PUT', corpo); showToast('Assinaturas salvas.', 'success'); }
    catch (err) { showToast(err.message, 'error'); }
});

const qs = new URLSearchParams(location.search);
carregarDia(/^\d{4}-\d{2}-\d{2}$/.test(qs.get('data') || '') ? qs.get('data') : iso(new Date()));
carregarSig();
