"""Canlı izleme sayfası: ajan ne yapıyor, ne elde ediyor, dersler nasıl değişiyor.

    streamlit run viewer.py

Sadece results/ altındaki dosyaları OKUR; çalışan deneye hiçbir şekilde
dokunmaz. Deney sürerken de açılabilir: sayfa her 15 dakikada bir kendini
yeniler, "Yenile" düğmesi hemen yeniler (Yiğit'in seçimi).

Sekmeler (Yiğit'in seçimi): Genel / Tek deneme / Dersler.
"""

from __future__ import annotations

import json
from datetime import timedelta
from pathlib import Path

import altair as alt
import numpy as np
import pandas as pd
import streamlit as st
import yaml

ROOT = Path(__file__).resolve().parent
REFRESH_EVERY = timedelta(minutes=15)       # Yiğit: her 15 dakikada bir

TOOL_TR = {
    "sensitivity": "belirsizlik analizi",
    "simulate": "deneme simülasyonu",
    "choose_experiment": "deneyi seçti",
    "finish": "bitirmeye karar verdi",
}
AGENT_TR = {
    "llm": "LLM ajanı (dersleri kullanır)",
    "llm_nostrategy": "LLM ajanı, derssiz",
    "llm_nosens": "LLM ajanı, belirsizlik aracı yok",
    "llm_sonnet": "LLM ajanı, Sonnet modeli",
    "a_optimal": "A-optimal (matematiksel yöntem)",
    "random": "Rastgele",
    "round_robin": "Sırayla (sabit)",
}
STOP_TR = {"stable": "tahmin oturunca dur", "full_budget": "tüm bütçeyi harca"}
REASON_TR = {"stable": "tahmin oturdu", "budget": "bütçe bitti",
             "agent_finished": "ajan kendisi bitirdi"}
ERROR_HELP = "Parametre hatası: 0 = mükemmel, 1 = ortalama 10 kat yanlış, 0,3 ≈ 2 kat yanlış."


# ----------------------------------------------------------------- file reading
def read_json(p: Path):
    """None if the file is missing or half-written (the run may be writing it now)."""
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def read_jsonl(p: Path) -> list[dict]:
    out = []
    try:
        for line in p.read_text(encoding="utf-8").splitlines():
            try:
                out.append(json.loads(line))
            except ValueError:
                pass                       # last line may still be being written
    except OSError:
        pass
    return out


def find_runs(res: Path) -> list[dict]:
    """Every results/<cfg>/<model>/<agent>/<stopping>/run<k> folder."""
    runs = []
    for log in res.glob("*/*/*/run*/log.jsonl"):
        d = log.parent
        model, agent, stop = d.parts[-4], d.parts[-3], d.parts[-2]
        if model == "strategy":
            continue
        runs.append({"dir": d, "model": model, "agent": agent, "stopping": stop,
                     "run": int(d.name[3:]), "done": (d / "summary.json").exists(),
                     "mtime": log.stat().st_mtime})
    return runs


def load_config(res: Path) -> dict | None:
    name = res.name.split("_")[0]          # results/m3_trial -> configs/m3.yaml
    p = ROOT / "configs" / f"{name}.yaml"
    return yaml.safe_load(p.read_text(encoding="utf-8")) if p.exists() else None


def expected_jobs(cfg: dict, run_idx: int) -> list[tuple]:
    """(model, agent, stopping, run) pairs the config will produce for one run index."""
    jobs = []
    models = list(cfg["models"])
    llm = cfg.get("llm", {})
    comp = llm.get("model_comparison", {})
    for a in cfg.get("agents", []):
        if a == comp.get("agent"):
            jobs += [(m, a, comp["stopping"], run_idx) for m in comp["models"]]
            continue
        modes = llm.get("stopping_modes", cfg["stopping"]["modes"]) if a.startswith("llm") \
            else cfg["stopping"]["modes"]
        jobs += [(m, a, s, run_idx) for m in models for s in modes]
    return jobs


def model_role(cfg: dict | None, m: str) -> str:
    if not cfg:
        return ""
    sp = cfg.get("split", {})
    if m in sp.get("train", []):
        return "eğitim"
    if m in sp.get("test", []):
        return "test"
    if m in sp.get("development", []):
        return "geliştirme"
    return ""


def run_usd(run: dict) -> float:
    s = read_json(run["dir"] / "summary.json")
    if s:
        return float(s.get("llm_cost_usd") or 0)
    st_ = read_json(run["dir"] / "agent_state.json")
    return float((st_ or {}).get("usage", {}).get("total_usd") or 0)


def reflector_usd(res: Path) -> float:
    tot = 0.0
    for p in (res / "strategy").glob("*/*/after_*.json"):
        tot += float(((read_json(p) or {}).get("usage") or {}).get("total_usd") or 0)
    return tot


# ------------------------------------------------------------------- model (for curves)
@st.cache_resource(show_spinner="Model yükleniyor...")
def load_task(res_name: str, model_name: str, run_idx: int):
    """Same hidden model and agent copy the run used (true values = model's own)."""
    from afr.runner import build_task, identifiable_mask
    cfg = load_config(Path(res_name))
    mcfg = dict(cfg["models"][model_name])
    mcfg["file"] = str(ROOT / mcfg["file"])
    lab, tools = build_task(mcfg, cfg, int(cfg["seed"]) * 1000 + run_idx)
    mask = identifiable_mask(cfg["models"][model_name], tools.model.param_ids)
    return lab, tools.model, mask


def initial_guess(cfg: dict, lab, run_idx: int) -> np.ndarray:
    """The run's starting guess (same seed as runner.build_task)."""
    from afr.lab import perturb_parameters
    rng = np.random.default_rng([int(cfg["seed"]) * 1000 + run_idx, 999])
    return perturb_parameters(lab.true_params, cfg["lab"]["perturbation_factor"], rng)


def describe(exp: dict) -> str:
    iv = exp.get("intervention", {"type": "none"})
    if iv.get("type") == "initial":
        what = f"{iv['species']} başlangıç miktarı ×{float(iv['factor']):g}"
    elif iv.get("type") == "knockdown":
        what = f"{iv['species']} baskılandı (%10'da tutuldu)"
    else:
        what = "Müdahale yok (sistem kendi hâlinde)"
    spacing = "başta sık" if exp.get("spacing") == "early" else "eşit aralıklı"
    return f"{what} · ölçülen: {', '.join(exp['measure'])} · {exp['n_points']} nokta, {spacing}"


def short_reason(text: str | None, n: int = 90) -> str:
    text = (text or "").replace("\n", " ")
    return text if len(text) <= n else text[: n - 1] + "…"


# ===================================================================== page
st.set_page_config(page_title="Ajan izleme", page_icon="🔬", layout="wide")

with st.sidebar:
    st.header("🔬 Ajan izleme")
    folders = sorted([p for p in (ROOT / "results").glob("*") if p.is_dir()],
                     key=lambda p: p.stat().st_mtime, reverse=True)
    if not folders:
        st.error("results/ klasöründe sonuç yok. Önce run.py çalıştırılmalı.")
        st.stop()
    res = st.selectbox("Sonuç klasörü", folders, format_func=lambda p: p.name)
    if st.button("🔄 Yenile", width="stretch"):
        st.rerun()
    auto = st.toggle("Her 15 dakikada kendiliğinden yenile", value=True)
    st.caption("Bu sayfa sadece dosyaları okur; çalışan deneyi etkilemez.")


@st.fragment(run_every=REFRESH_EVERY if auto else None)
def body():
    cfg = load_config(res)
    runs = find_runs(res)
    st.caption(f"Son okuma: {pd.Timestamp.now():%H:%M:%S}")
    tab1, tab2, tab3 = st.tabs(["📊 Genel", "🔎 Tek deneme", "📚 Dersler"])
    with tab1:
        overview(cfg, runs)
    with tab2:
        single_run(cfg, runs)
    with tab3:
        lessons_tab(cfg)


# ---------------------------------------------------------------------- Genel
def overview(cfg, runs):
    if not runs:
        st.info("Henüz hiçbir deneme başlamamış.")
        return
    llm_usd = sum(run_usd(r) for r in runs)
    refl = reflector_usd(res)
    n_runs = max(r["run"] for r in runs) + 1
    expected = [j for k in range(n_runs) for j in expected_jobs(cfg, k)] if cfg else []
    done = {(r["model"], r["agent"], r["stopping"], r["run"]) for r in runs if r["done"]}
    running = [r for r in runs if not r["done"]]
    running.sort(key=lambda r: r["mtime"], reverse=True)

    c = st.columns(4)
    c[0].metric("Biten işler", f"{len(done)} / {len(expected) or '?'}",
                help="Bir iş = bir model × bir ajan × bir durma kuralı × bir koşu.")
    c[1].metric("Toplam yapay zekâ harcaması", f"${llm_usd + refl:.3f}",
                help=f"Ajanlar: ${llm_usd:.4f}, ders yazan reflektör: ${refl:.4f}")
    c[2].metric("Koşu sayısı (şimdiye kadar)", n_runs)
    if running:
        r = running[0]
        c[3].metric("Şu an çalışan", f"{r['model']} · {r['agent']}",
                    help=f"{STOP_TR.get(r['stopping'], r['stopping'])}, koşu {r['run']}")
    else:
        c[3].metric("Şu an çalışan", "—")

    if expected:
        st.subheader("İlerleme")
        prog = {}
        for (m, a, s, k) in expected:
            key = (AGENT_TR.get(a, a), STOP_TR.get(s, s), k)
            tot, ok = prog.get(key, (0, 0))
            prog[key] = (tot + 1, ok + ((m, a, s, k) in done))
        rows = [{"Ajan": a, "Durma kuralı": s, "Koşu": k, "Biten model": ok,
                 "Toplam model": tot, "İlerleme": ok / tot}
                for (a, s, k), (tot, ok) in prog.items()]
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch",
                     height=38 + 35 * len(rows),
                     column_config={"İlerleme": st.column_config.ProgressColumn(
                         format="percent", min_value=0, max_value=1)})

    st.subheader("Her denemenin sonucu")
    st.caption(ERROR_HELP + " Tahmin hatası: ajanın hiç yapmadığı 5 yeni deneyi ne kadar "
               "iyi öngördüğü (aynı ölçek).")
    rows = []
    for r in sorted(runs, key=lambda r: (r["run"], r["agent"], r["stopping"], r["model"])):
        s = read_json(r["dir"] / "summary.json")
        steps = read_jsonl(r["dir"] / "log.jsonl")
        rows.append({
            "Model": r["model"], "Tür": model_role(cfg, r["model"]),
            "Ajan": AGENT_TR.get(r["agent"], r["agent"]),
            "Durma kuralı": STOP_TR.get(r["stopping"], r["stopping"]), "Koşu": r["run"],
            "Durum": "bitti" if s else "çalışıyor",
            "Deney sayısı": len(steps),
            "Bütçe": f"{s['budget_used']:g}/{s['budget']:g}" if s else
                     (f"{steps[-1]['record']['remaining_budget']:g} kaldı" if steps else ""),
            "Hata başta": s["param_error_initial"] if s else None,
            "Hata şimdi/sonda": s["param_error_final"] if s else
                                (steps[-1]["param_error"] if steps else None),
            "Tahmin hatası başta": s["heldout_error_initial"] if s else None,
            "Tahmin hatası sonda": s["heldout_error_final"] if s else None,
            "Neden durdu": REASON_TR.get(s["stop_reason"], s["stop_reason"]) if s else "",
            "LLM $": run_usd(r),
        })
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch",
                 column_config={k: st.column_config.NumberColumn(format="%.3f") for k in
                                ("Hata başta", "Hata şimdi/sonda", "Tahmin hatası başta",
                                 "Tahmin hatası sonda")}
                 | {"LLM $": st.column_config.NumberColumn(format="$%.4f")})


# ------------------------------------------------------------------ Tek deneme
def single_run(cfg, runs):
    if not runs:
        st.info("Henüz hiçbir deneme başlamamış.")
        return
    latest = max(runs, key=lambda r: r["mtime"])
    c = st.columns(4)

    def pick(col, label, options, default, fmt=str, key=None):
        options = sorted(set(options), key=str)
        i = options.index(default) if default in options else 0
        return col.selectbox(label, options, index=i, format_func=fmt, key=key)

    agent = pick(c[0], "Ajan", [r["agent"] for r in runs], latest["agent"],
                 lambda a: AGENT_TR.get(a, a), "sr_agent")
    r1 = [r for r in runs if r["agent"] == agent]
    stop = pick(c[1], "Durma kuralı", [r["stopping"] for r in r1], latest["stopping"],
                lambda s: STOP_TR.get(s, s), "sr_stop")
    r2 = [r for r in r1 if r["stopping"] == stop]
    k = pick(c[2], "Koşu", [r["run"] for r in r2], latest["run"], key="sr_run")
    r3 = [r for r in r2 if r["run"] == k]
    model = pick(c[3], "Model", [r["model"] for r in r3], latest["model"],
                 lambda m: f"{m} ({model_role(cfg, m)})" if model_role(cfg, m) else m, "sr_model")
    run = next(r for r in r3 if r["model"] == model)

    steps = read_jsonl(run["dir"] / "log.jsonl")
    summary = read_json(run["dir"] / "summary.json")
    state = read_json(run["dir"] / "agent_state.json") or {}
    lab = model_obj = mask = None
    if cfg:
        try:
            lab, model_obj, mask = load_task(str(res), model, k)
        except Exception as e:               # model files missing etc.: show the rest anyway
            st.warning(f"Model yüklenemedi, eğriler gösterilmeyecek: {e}")

    # ---- top numbers
    usage = (summary or {}).get("llm_usage") or state.get("usage") or {}
    by_role = usage.get("by_role", {})
    err0 = summary["param_error_initial"] if summary else None
    err0_guess = np.array(summary["initial_guess"]) if summary else None
    if lab is not None and err0_guess is None:
        err0_guess = initial_guess(cfg, lab, k)
    if err0 is None and err0_guess is not None:
        from afr.runner import param_error
        err0 = param_error(err0_guess, lab.true_params, mask)
    err_now = steps[-1]["param_error"] if steps else err0
    c = st.columns(5)
    c[0].metric("Durum", ("bitti: " + REASON_TR.get(summary["stop_reason"], "")) if summary
                else "çalışıyor")
    c[1].metric("Deney sayısı", len(steps))
    if steps:
        rec = steps[-1]["record"]
        budget = (summary or {}).get("budget") or (lab.budget if lab else None)
        c[2].metric("Kalan bütçe", f"{rec['remaining_budget']:g}" +
                    (f" / {budget:g}" if budget else ""))
    c[3].metric("Parametre hatası", f"{err_now:.3f}" if err_now is not None else "—",
                delta=f"{err_now - err0:+.3f}" if (err0 is not None and err_now is not None)
                else None, delta_color="inverse", help=ERROR_HELP + " Ok: başlangıca göre fark.")
    n_calls = sum(int(v.get("calls", 0)) for v in by_role.values())
    c[4].metric("Yapay zekâ çağrısı", n_calls, help=f"Maliyet: ${usage.get('total_usd', 0):.4f}")

    if state.get("plan"):
        with st.expander("📝 Planlayıcının başta yazdığı plan", expanded=False):
            st.markdown(state["plan"])

    if by_role:
        st.markdown("**Yapay zekâ çağrıları ve token sayıları (rol başına)**")
        st.caption("Token = modelin okuduğu/yazdığı kelime parçası. 'Önbellekten okunan' "
                   "tokenlar 10 kat ucuzdur.")
        role_tr = {"planner": "Planlayıcı", "executor": "Yürütücü", "reflector": "Reflektör"}
        st.dataframe(pd.DataFrame([{
            "Rol": role_tr.get(r, r), "Çağrı": v.get("calls", 0),
            "Okunan token": v.get("input_tokens", 0),
            "Önbellekten okunan": v.get("cache_read_input_tokens", 0),
            "Önbelleğe yazılan": v.get("cache_creation_input_tokens", 0),
            "Yazılan token": v.get("output_tokens", 0), "$": v.get("usd", 0)}
            for r, v in by_role.items()]), hide_index=True, width="stretch",
            column_config={"$": st.column_config.NumberColumn(format="$%.4f")})

    if not steps:
        st.info("Bu deneme henüz ilk deneyini almadı.")
        return

    # ---- summary table (Yiğit: table on top, cards below)
    st.subheader("Adımlar")
    rows = []
    for s in steps:
        log = s.get("agent_log") or {}
        rows.append({
            "Adım": s["step"] + 1, "Deney": describe(s["record"]["experiment"]),
            "Maliyet": s["record"]["cost"], "Kalan bütçe": s["record"]["remaining_budget"],
            "Hata sonrası": s["param_error"],
            "En büyük değişim": 100 * (s["fit"].get("max_relative_change") or 0),
            "Araç çağrısı": len(log.get("tool_calls", [])) or None,
            "LLM $": log.get("usd"), "Gerekçe": short_reason(log.get("reason")),
        })
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch",
                 column_config={"Hata sonrası": st.column_config.NumberColumn(format="%.3f"),
                                "En büyük değişim": st.column_config.NumberColumn(
                                    format="%.0f%%", help="Bu deneyden sonra en çok değişen "
                                    "parametrenin yüzde değişimi."),
                                "LLM $": st.column_config.NumberColumn(format="$%.4f")})

    # ---- charts
    g1, g2 = st.columns(2)
    with g1:
        st.markdown("**Parametre hatası, adım adım**")
        df = pd.DataFrame({"Adım": [0] + [s["step"] + 1 for s in steps],
                           "Hata": [err0 if err0 is not None else np.nan]
                           + [s["param_error"] for s in steps]})
        st.altair_chart(alt.Chart(df).mark_line(point=True).encode(
            x=alt.X("Adım:Q", axis=alt.Axis(tickMinStep=1), title="Adım (0 = başlangıç tahmini)"),
            y=alt.Y("Hata:Q", title="Parametre hatası", scale=alt.Scale(zero=True)),
            tooltip=["Adım", alt.Tooltip("Hata", format=".3f")]), width="stretch")
        st.caption(ERROR_HELP)
    with g2:
        st.markdown("**Her parametre gerçeğinden kaç kat uzak?**")
        if lab is not None:
            ids = model_obj.param_ids
            pts = []
            if err0_guess is not None:
                pts += [{"Adım": 0, "Parametre": p + ("" if mask[j] else " *"),
                         "Oran": err0_guess[j] / lab.true_params[j]} for j, p in enumerate(ids)]
            for s in steps:
                for j, (p, v) in enumerate(zip(ids, s["estimate"])):
                    pts.append({"Adım": s["step"] + 1, "Parametre": p + ("" if mask[j] else " *"),
                                "Oran": v / lab.true_params[j]})
            df = pd.DataFrame(pts)
            band = alt.Chart(pd.DataFrame({"y": [1.0]})).mark_rule(strokeDash=[4, 4]).encode(y="y")
            lines = alt.Chart(df).mark_line(point=True).encode(
                x=alt.X("Adım:Q", axis=alt.Axis(tickMinStep=1), title="Adım (0 = başlangıç tahmini)"),
                y=alt.Y("Oran:Q", scale=alt.Scale(type="log"), title="tahmin / gerçek"),
                color=alt.Color("Parametre:N", legend=alt.Legend(columns=2)),
                tooltip=["Parametre", "Adım", alt.Tooltip("Oran", format=".3g")])
            st.altair_chart((lines + band).interactive(), width="stretch")
            st.caption("1 = tam doğru (kesik çizgi). 10 = 10 kat fazla, 0,1 = 10 kat az. "
                       "* = puanlanmayan (hiçbir deneyle bulunamayan) parametre. "
                       "Grafiği fareyle yakınlaştırabilir, çizgilerin üstüne gelip "
                       "değerleri görebilirsin.")

    # ---- cards
    st.subheader("Adım adım hikâye")
    for s in steps:
        log = s.get("agent_log") or {}
        rec = s["record"]
        title = (f"Adım {s['step'] + 1}: {describe(rec['experiment'])} — maliyet {rec['cost']:g}, "
                 f"hata {s['param_error']:.3f}")
        with st.expander(title):
            if log.get("reason"):
                st.markdown(f"**Ajanın gerekçesi:** {log['reason']}")
            if "conversation" in log:
                st.markdown("**Ajanın bu adımdaki ara düşünceleri ve araç kullanımı:**")
                show_conversation(log["conversation"], log.get("calls", []))
            elif log.get("tool_calls"):
                st.markdown("**Kullandığı araçlar:** " + " → ".join(
                    TOOL_TR.get(t, t) for t in log["tool_calls"]))
                st.caption("Bu koşuda ara düşünceler kaydedilmedi (sonraki koşularda olacak).")
            if "a_score_now" in log:
                st.markdown(f"A-optimal puanı: {log['a_score_now']:.3g} → "
                            f"{log['a_score_after']:.3g} (küçük = daha az belirsizlik)")
            f = s["fit"]
            st.markdown(f"**Uydurma sonucu:** en büyük değişim %{100 * f.get('max_relative_change', 0):.0f}, "
                        f"uyum (chi²/nokta) {f.get('chi2_per_point', float('nan')):.2f}, "
                        f"aynı sonuca varan başlangıç {f.get('starts_agreeing', '?')}")
            if model_obj is not None:
                measurement_chart(model_obj, rec, np.array(s["estimate"]))
    fin = state.get("finish_step_log")
    if fin or (summary and summary.get("stop_reason") == "agent_finished"):
        with st.expander("🏁 Ajanın bitirme kararı"):
            st.markdown(f"**Gerekçe:** {(fin or {}).get('finish_reason') or state.get('finished')}")
            if fin and "conversation" in fin:
                show_conversation(fin["conversation"], fin.get("calls", []))


def show_conversation(conv: list[dict], calls: list[dict]):
    i_call = 0
    for m in conv:
        if m["role"] == "assistant":
            c = calls[i_call] if i_call < len(calls) else None
            i_call += 1
            if c:
                st.caption(f"Yapay zekâ çağrısı {i_call}: {c['input_tokens'] + c['cache_read_input_tokens'] + c['cache_creation_input_tokens']} "
                           f"token okudu, {c['output_tokens']} yazdı, ${c['usd']:.5f}")
        for b in m["content"]:
            t = b.get("type")
            if t == "thinking" and b.get("text"):
                st.markdown(f"> 💭 *{b['text']}*")
            elif t == "text" and b.get("text"):
                st.markdown(("💬 " if m["role"] == "assistant" else "ℹ️ ") + b["text"])
            elif t == "tool_use":
                st.markdown(f"🔧 **{TOOL_TR.get(b['name'], b['name'])}** (`{b['name']}`) çağrıldı:")
                st.code(json.dumps(b.get("input"), indent=1, ensure_ascii=False), language="json",
                        wrap_lines=True)
            elif t == "tool_result":
                txt = b.get("content")
                try:
                    txt = json.dumps(json.loads(txt), indent=1, ensure_ascii=False)
                except (TypeError, ValueError):
                    pass
                st.markdown("↩️ Aracın cevabı" + (" (hata)" if b.get("is_error") else "") + ":")
                st.code(str(txt)[:4000], language="json", wrap_lines=True)


def measurement_chart(model_obj, rec: dict, estimate: np.ndarray):
    exp = rec["experiment"]
    t_end = model_obj.t_end
    early = exp.get("spacing") == "early"
    dense = np.geomspace(t_end / 1000, t_end, 200) if early else np.linspace(t_end / 200, t_end, 200)
    try:
        curve = model_obj.simulate({**exp, "_times": dense}, estimate)
    except Exception:
        curve = np.full((len(dense), len(exp["measure"])), np.nan)
    pts = pd.DataFrame([{"Zaman": t, "Değer": v, "Tür": sp}
                        for t, row in zip(rec["times"], rec["values"])
                        for sp, v in zip(exp["measure"], row)])
    line = pd.DataFrame([{"Zaman": t, "Değer": v, "Tür": sp}
                         for t, row in zip(dense, curve) for sp, v in zip(exp["measure"], row)])
    xs = alt.Scale(type="log") if early else alt.Scale()
    ch = (alt.Chart(line).mark_line().encode(
              x=alt.X("Zaman:Q", scale=xs), y="Değer:Q", color="Tür:N")
          + alt.Chart(pts).mark_point(filled=True, size=45).encode(
              x=alt.X("Zaman:Q", scale=xs), y="Değer:Q", color="Tür:N",
              tooltip=["Tür", alt.Tooltip("Zaman", format=".3g"),
                       alt.Tooltip("Değer", format=".3g")]))
    st.altair_chart(ch.properties(height=260), width="stretch")
    st.caption("Noktalar: bu deneyde ölçülen (gürültülü) değerler. Çizgi: ajanın bu deneyden "
               "sonraki tahminiyle modelin çizdiği eğri. Çizgi noktalardan geçiyorsa model "
               "veriye oturmuş demektir." + (" Zaman ekseni logaritmik (başta sık ölçüm)."
                                              if early else ""))


# --------------------------------------------------------------------- Dersler
def lessons_tab(cfg):
    base = res / "strategy"
    chains = sorted(base.glob("*/run*/train_order.json"))
    if not chains:
        st.info("Henüz ders yazılmadı (ilk eğitim modeli bitince reflektör ilk dersleri yazar).")
        return
    c = st.columns(2)
    stops = sorted({p.parts[-3] for p in chains})
    stop = c[0].selectbox("Durma kuralı", stops, format_func=lambda s: STOP_TR.get(s, s),
                          key="ls_stop")
    ks = sorted({int(p.parts[-2][3:]) for p in chains if p.parts[-3] == stop})
    k = c[1].selectbox("Koşu", ks, key="ls_run")
    d = base / stop / f"run{k}"
    order = read_json(d / "train_order.json") or []
    snaps = []                                    # (model, after_<m>.json content)
    for m in order:
        a = read_json(d / f"after_{m}.json")
        if a is None:
            break
        snaps.append((m, a))
    st.markdown("**Eğitim modellerinin sırası:** " + " → ".join(
        f"**{m}**" if i < len(snaps) else f"{m} (bekliyor)" for i, m in enumerate(order)))
    st.caption("Reflektör (ders yazan yapay zekâ) her eğitim modelinden sonra dersleri oylar: "
               "+1 işe yaradı, −1 yanılttı, 0 bu modelde geçerli değildi. Puan 0'a inen ders "
               "silinir. Test modellerinde dersler donar, değişmez.")
    if not snaps:
        st.info("İlk eğitim modeli henüz bitmedi.")
        return
    refl_usd = sum(float((a.get("usage") or {}).get("total_usd") or 0) for _, a in snaps)
    st.metric("Reflektör harcaması (bu zincir)", f"${refl_usd:.4f}")

    # ---- score table
    st.subheader("Puan tablosu")
    all_ids = sorted({l["id"] for _, a in snaps for l in a["lessons"]})
    last = {l["id"]: l for l in snaps[-1][1]["lessons"]}
    rows = []
    for i in all_ids:
        row = {"No": i, "Ders (son hâli)": last[i]["text"] if i in last else ""}
        for m, a in snaps:
            l = next((x for x in a["lessons"] if x["id"] == i), None)
            row[f"{m} sonrası"] = ("—" if l is None else
                                   ("silindi" if l.get("removed") else str(l["score"])))
        rows.append(row)
    df = pd.DataFrame(rows)

    def color(v):
        if v == "silindi":
            return "background-color: #f8d7da"
        if v == "—":
            return "color: #999"
        return ""
    st.dataframe(df.style.map(color), hide_index=True, width="stretch",
                 column_config={"Ders (son hâli)": st.column_config.TextColumn(width="large")})
    st.caption("— : ders o noktada henüz yoktu.")

    # ---- per-model changes
    st.subheader("Model model değişiklikler")
    prev: dict[int, dict] = {}
    for m, a in snaps:
        with st.expander(f"{m} sonrası", expanded=(m == snaps[-1][0])):
            for l in sorted(a["lessons"], key=lambda x: x["id"]):
                votes = [h for h in l.get("history", []) if h.get("after") == m]
                vote_txt = "".join(f"\n\n**Oy {int(h['vote']):+d}:** {h.get('why', '')}"
                                   for h in votes)
                was = prev.get(l["id"])
                if l.get("added") == m:
                    st.success(f"🆕 **Yeni ders {l['id']}:** {l['text']}")
                elif l.get("removed") == m:
                    st.error(f"🗑️ **Silindi, ders {l['id']}:** {l['text']}" + vote_txt +
                             (f"\n\n*Neden:* {l['why']}" if l.get("why") and not votes else ""))
                elif l.get("removed"):
                    continue                      # removed earlier: shown there
                elif was and was["text"] != l["text"]:
                    st.warning(f"✏️ **Yeniden yazıldı, ders {l['id']}** (puan {l['score']})"
                               f"\n\n*Eski:* {was['text']}\n\n*Yeni:* {l['text']}" + vote_txt)
                elif votes:
                    st.info(f"**Ders {l['id']}** (puan {l['score']}): {l['text']}" + vote_txt)
            if a.get("reflector_answer", {}).get("error"):
                st.error("Reflektör bu modelde geçerli bir güncelleme veremedi; dersler aynı kaldı.")
        prev = {l["id"]: l for l in a["lessons"]}

    st.subheader("Ajanın şu an okuduğu ders listesi")
    act = sorted([l for l in snaps[-1][1]["lessons"] if not l.get("removed")],
                 key=lambda l: (-l["score"], l["id"]))
    st.markdown("\n".join(f"- (puan {l['score']}) {l['text']}" for l in act))


body()
