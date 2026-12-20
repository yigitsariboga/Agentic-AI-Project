"""Live page to watch the agent: what it does, what it gets, how the lessons change.

    streamlit run viewer.py

It only READS the files under results/ and never touches a running experiment,
so it can be opened while one runs. It reloads every 15 minutes; "Yenile"
(Refresh) reloads now. Turkish or English, chosen in the sidebar
(English when it opens: set AFR_VIEWER_LANG=en, as demo\4_viewer.cmd does).
Tabs (Yigit's choice): Genel / Tek deneme / Dersler (Overview / Single run / Lessons).
"""

from __future__ import annotations

import json
import os
from datetime import timedelta
from pathlib import Path

import altair as alt
import numpy as np
import pandas as pd
import streamlit as st
import yaml

ROOT = Path(__file__).resolve().parent
REFRESH_EVERY = timedelta(minutes=15)       # Yigit: every 15 minutes
# language when the page opens: Turkish, or English with AFR_VIEWER_LANG=en
# (demo\4_viewer.cmd sets it for the English viva demo)
DEFAULT_LANG = "en" if os.environ.get("AFR_VIEWER_LANG", "").lower().startswith("en") else "tr"
LANG = DEFAULT_LANG                         # set from the sidebar on every run
REPEAT: int | None = None                   # Yigit: narrow the page to one repeat (None = all)


def L(tr: str, en: str) -> str:
    """Pick the text for the chosen language."""
    return en if LANG == "en" else tr


def tool_name(n: str) -> str:
    return {"sensitivity": L("belirsizlik analizi", "uncertainty analysis"),
            "simulate": L("deneme simülasyonu", "trial simulation"),
            "choose_experiment": L("deneyi seçti", "chose the experiment"),
            "finish": L("bitirmeye karar verdi", "decided to finish")}.get(n, n)


def agent_name(a: str) -> str:
    return {"llm": L("LLM ajanı (dersleri kullanır)", "LLM agent (uses lessons)"),
            "llm_nostrategy": L("LLM ajanı, derssiz", "LLM agent, no lessons"),
            "llm_nosens": L("LLM ajanı, belirsizlik aracı yok",
                            "LLM agent, no uncertainty tool"),
            "llm_sonnet": L("LLM ajanı, Sonnet modeli", "LLM agent, Sonnet model"),
            "llm_anon": L("LLM ajanı, isimler gizli", "LLM agent, names hidden"),
            "llm_2pass": L("LLM ajanı, iki öğrenme turu", "LLM agent, two learning passes"),
            "llm_2pass_pass1": L("LLM ajanı, iki tur (1. tur eğitimi)",
                                 "LLM agent, two passes (pass 1 training)"),
            "a_optimal": L("A-optimal (matematiksel yöntem)", "A-optimal (mathematical design)"),
            "random": L("Rastgele", "Random"),
            "round_robin": L("Sırayla (sabit)", "Round robin (fixed)")}.get(a, a)


def stop_name(s: str) -> str:
    return {"stable": L("tahmin oturunca dur", "stop when estimate is stable"),
            "full_budget": L("tüm bütçeyi harca", "spend the full budget")}.get(s, s)


def reason_name(r: str) -> str:
    return {"stable": L("tahmin oturdu", "estimate stable"),
            "budget": L("bütçe bitti", "budget used up"),
            "agent_finished": L("ajan kendisi bitirdi", "agent finished itself")}.get(r, r)


def rep_name(k: int) -> str:
    """Repeats are shown counted from 1 (like run.py --run-index); folders are run0, run1, ..."""
    return L(f"Tekrar {k + 1}", f"Repeat {k + 1}")


def ago(ts: float) -> str:
    m = int(max(0, pd.Timestamp.now().timestamp() - ts) // 60)
    if m < 60:
        return L(f"{m} dk önce", f"{m} min ago")
    return L(f"{m // 60} sa {m % 60} dk önce", f"{m // 60} h {m % 60} min ago")


def error_help() -> str:
    return L("Parametre hatası: 0 = mükemmel, 1 = ortalama 10 kat yanlış, 0,3 ≈ 2 kat yanlış.",
             "Parameter error: 0 = perfect, 1 = off by 10x on average, 0.3 ≈ off by 2x.")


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
    """(model, agent, stopping, run) tuples the config will produce for one run index."""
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
        return L("eğitim", "training")
    if m in sp.get("test", []):
        return "test"
    if m in sp.get("development", []):
        return L("geliştirme", "development")
    return ""


def run_usd(run: dict) -> float:
    s = read_json(run["dir"] / "summary.json")
    if s:
        return float(s.get("llm_cost_usd") or 0)
    st_ = read_json(run["dir"] / "agent_state.json")
    return float((st_ or {}).get("usage", {}).get("total_usd") or 0)


def reflector_usd(res: Path, repeat: int | None = None) -> float:
    tot = 0.0
    for p in (res / "strategy").rglob("after_*.json"):
        if repeat is not None and p.parent.name != f"run{repeat}":
            continue
        tot += float(((read_json(p) or {}).get("usage") or {}).get("total_usd") or 0)
    return tot


# ------------------------------------------------------------------- model (for curves)
@st.cache_resource(show_spinner=False)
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
        what = L(f"{iv['species']} başlangıç miktarı ×{float(iv['factor']):g}",
                 f"{iv['species']} starting amount ×{float(iv['factor']):g}")
    elif iv.get("type") == "knockdown":
        what = L(f"{iv['species']} baskılandı (%10'da tutuldu)",
                 f"{iv['species']} knocked down (held at 10%)")
    else:
        what = L("Müdahale yok (sistem kendi hâlinde)", "No intervention (system left alone)")
    early = exp.get("spacing") == "early"
    spacing = L("başta sık", "dense early") if early else L("eşit aralıklı", "evenly spaced")
    meas = ", ".join(exp["measure"])
    return L(f"{what} · ölçülen: {meas} · {exp['n_points']} nokta, {spacing}",
             f"{what} · measured: {meas} · {exp['n_points']} points, {spacing}")


def short_reason(text: str | None, n: int = 90) -> str:
    text = (text or "").replace("\n", " ")
    return text if len(text) <= n else text[: n - 1] + "…"


# ===================================================================== page
st.set_page_config(page_title="Agent viewer" if DEFAULT_LANG == "en" else "Ajan izleme / Agent viewer", page_icon="🔬", layout="wide")

with st.sidebar:
    LANG = "en" if st.radio("Language / Dil" if DEFAULT_LANG == "en" else "Dil / Language",
                            ["Türkçe", "English"], horizontal=True,
                            index=0 if DEFAULT_LANG == "tr" else 1,
                            key="lang") == "English" else "tr"
    st.header(L("🔬 Ajan izleme", "🔬 Agent viewer"))
    folders = sorted([p for p in (ROOT / "results").glob("*") if p.is_dir()],
                     key=lambda p: p.stat().st_mtime, reverse=True)
    if not folders:
        st.error(L("results/ klasöründe sonuç yok. Önce run.py çalıştırılmalı.",
                   "No results in results/ yet. Run run.py first."))
        st.stop()
    res = st.selectbox(L("Sonuç klasörü", "Results folder"), folders, format_func=lambda p: p.name)
    _reps = sorted({r["run"] for r in find_runs(res)}) or [0]
    REPEAT = st.selectbox(L("Tekrar", "Repeat"), [None] + _reps,
                          format_func=lambda k: L("Hepsi", "All") if k is None else rep_name(k),
                          key=f"repeat_{LANG}",
                          help=L("Seçince bütün sekmeler sadece o tekrarı gösterir.",
                                 "When chosen, every tab shows only that repeat."))
    if st.button(L("🔄 Yenile", "🔄 Refresh"), width="stretch"):
        st.rerun()
    auto = st.toggle(L("Her 15 dakikada kendiliğinden yenile", "Reload by itself every 15 minutes"),
                     value=True)
    st.caption(L("Bu sayfa sadece dosyaları okur; çalışan deneyi etkilemez.",
                 "This page only reads files; it does not affect a running experiment."))


@st.fragment(run_every=REFRESH_EVERY if auto else None)
def body():
    cfg = load_config(res)
    all_runs = find_runs(res)
    runs = [r for r in all_runs if REPEAT is None or r["run"] == REPEAT]
    st.caption(L("Son okuma", "Last read") + f": {pd.Timestamp.now():%H:%M:%S}")
    tab1, tab2, tab3 = st.tabs([L("📊 Genel", "📊 Overview"), L("🔎 Tek deneme", "🔎 Single run"),
                                L("📚 Dersler", "📚 Lessons")])
    with tab1:
        repeat_boxes(cfg, all_runs)
        overview(cfg, runs)
    with tab2:
        single_run(cfg, runs)
    with tab3:
        lessons_tab(cfg)


def no_runs():
    st.info(L("Henüz hiçbir deneme başlamamış.", "No run has started yet."))


# ---------------------------------------------------------------------- Genel
def repeat_boxes(cfg, all_runs):
    """Yigit: one box per repeat, side by side (repeats 2 and 3 run in parallel)."""
    if not all_runs:
        return
    reps = sorted({r["run"] for r in all_runs})
    st.subheader(L("Tekrarlar", "Repeats"))
    cols = st.columns(min(len(reps), 4))
    for i, k in enumerate(reps):
        rr = [r for r in all_runs if r["run"] == k]
        done = {(r["model"], r["agent"], r["stopping"]) for r in rr if r["done"]}
        exp = {(m, a, s) for (m, a, s, _) in expected_jobs(cfg, k)} if cfg else set()
        n_exp = len(exp) or len(rr)
        n_done = len(done & exp) if exp else len(done)
        extra = len(done - exp) if exp else 0          # e.g. llm_2pass pass-1 runs
        usd = sum(run_usd(r) for r in rr) + reflector_usd(res, k)
        live = sorted([r for r in rr if not r["done"]], key=lambda r: r["mtime"], reverse=True)
        last = max(r["mtime"] for r in rr)
        with cols[i % len(cols)].container(border=True):
            st.markdown(f"**{rep_name(k)}**" + (" 🟢" if live and
                        pd.Timestamp.now().timestamp() - live[0]["mtime"] < 3600 else ""))
            st.progress(min(1.0, n_done / n_exp) if n_exp else 0.0,
                        text=L(f"{n_done} / {n_exp} iş bitti", f"{n_done} / {n_exp} jobs done")
                        + (L(f" (+{extra} ek)", f" (+{extra} extra)") if extra else ""))
            st.markdown(L("Harcama", "Spent") + f": **${usd:.3f}**")
            n_live = sum(1 for r in live if is_live(r))
            st.markdown(L(f"Şu an çalışan: **{n_live} iş**", f"Running now: **{n_live} jobs**")
                        + (L(" (aşağıdaki tabloda)", " (see the table below)") if n_live else ""))
            st.caption(L("Son değişiklik", "Last change") + f": {ago(last)}")
    st.caption(L("🟢 = son bir saatte dosya yazdı (çalışıyor). İşler: o tekrarda yapılacak model × "
                 "ajan × durma kuralı sayısı.",
                 "🟢 = wrote a file in the last hour (running). Jobs: model × agent × stopping "
                 "rule combinations of that repeat."))
    running_table(all_runs)


LIVE_WINDOW_S = 3600        # a job that wrote a file in the last hour counts as running


def is_live(r: dict) -> bool:
    return not r["done"] and pd.Timestamp.now().timestamp() - r["mtime"] < LIVE_WINDOW_S


def running_table(all_runs):
    """Yigit: one row per job running now, so parallel windows all show up."""
    live = sorted([r for r in all_runs if is_live(r)], key=lambda r: r["mtime"], reverse=True)
    st.subheader(L("Şu an çalışanlar", "Running now"))
    if not live:
        st.info(L("Son bir saatte dosya yazan, bitmemiş iş yok.",
                  "No unfinished job wrote a file in the last hour."))
        return
    rows = []
    for r in live:
        steps = read_jsonl(r["dir"] / "log.jsonl")
        rows.append({
            L("Tekrar", "Repeat"): r["run"] + 1, L("Ajan", "Agent"): agent_name(r["agent"]),
            "Model": r["model"], L("Durma kuralı", "Stopping rule"): stop_name(r["stopping"]),
            L("Deney sayısı", "Experiments"): len(steps),
            L("Hata şimdi", "Error now"): steps[-1]["param_error"] if steps else None,
            L("Son yazma", "Last write"): ago(r["mtime"]),
        })
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch",
                 column_config={L("Hata şimdi", "Error now"):
                                st.column_config.NumberColumn(format="%.3f")})
    st.caption(L("Bir satır = bitmemiş ve son bir saatte dosya yazmış bir iş. Bir pencere yeni "
                 "bir modele geçtiğinde, ilk deneyi bitene kadar (birkaç dakika) burada görünmez.",
                 "One row = an unfinished job that wrote a file in the last hour. When a window "
                 "moves to a new model, it shows up here once its first experiment is done "
                 "(a few minutes)."))


def overview(cfg, runs):
    if not runs:
        no_runs()
        return
    llm_usd = sum(run_usd(r) for r in runs)
    refl = reflector_usd(res, REPEAT)
    reps = sorted({r["run"] for r in runs})
    expected = [j for k in reps for j in expected_jobs(cfg, k)] if cfg else []
    done = {(r["model"], r["agent"], r["stopping"], r["run"]) for r in runs if r["done"]}
    running = [r for r in runs if not r["done"]]
    running.sort(key=lambda r: r["mtime"], reverse=True)

    c = st.columns(4)
    c[0].metric(L("Biten işler", "Finished jobs"), f"{len(done)} / {len(expected) or '?'}",
                help=L("Bir iş = bir model × bir ajan × bir durma kuralı × bir koşu.",
                       "One job = one model × one agent × one stopping rule × one run."))
    c[1].metric(L("Toplam yapay zekâ harcaması", "Total LLM spending"), f"${llm_usd + refl:.3f}",
                help=L(f"Ajanlar: ${llm_usd:.4f}, ders yazan reflektör: ${refl:.4f}",
                       f"Agents: ${llm_usd:.4f}, lesson-writing reflector: ${refl:.4f}"))
    c[2].metric(L("Gösterilen tekrar", "Repeat shown"),
                L("hepsi", "all") if REPEAT is None else str(REPEAT + 1),
                help=L("Sol menüden değiştir.", "Change it in the sidebar."))
    c[3].metric(L("Şu an çalışan iş", "Jobs running now"), sum(1 for r in running if is_live(r)),
                help=L("Hangileri olduğu yukarıdaki 'Şu an çalışanlar' tablosunda.",
                       "See the 'Running now' table above for which ones."))

    if expected:
        st.subheader(L("İlerleme", "Progress"))
        prog = {}
        for (m, a, s, k) in expected:
            key = (agent_name(a), stop_name(s), k)
            tot, ok = prog.get(key, (0, 0))
            prog[key] = (tot + 1, ok + ((m, a, s, k) in done))
        col_p = L("İlerleme", "Progress")
        rows = [{L("Ajan", "Agent"): a, L("Durma kuralı", "Stopping rule"): s,
                 L("Tekrar", "Repeat"): k + 1, L("Biten model", "Models done"): ok,
                 L("Toplam model", "Models in total"): tot, col_p: ok / tot}
                for (a, s, k), (tot, ok) in prog.items()]
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch",
                     height=38 + 35 * len(rows),
                     column_config={col_p: st.column_config.ProgressColumn(
                         format="percent", min_value=0, max_value=1)})

    st.subheader(L("Her denemenin sonucu", "Result of every run"))
    st.caption(error_help() + " " + L(
        "Tahmin hatası: ajanın hiç yapmadığı 5 yeni deneyi ne kadar iyi öngördüğü (aynı ölçek).",
        "Prediction error: how well it predicts 5 new experiments it never ran (same scale)."))
    e0, e1 = L("Hata başta", "Error at start"), L("Hata şimdi/sonda", "Error now/at end")
    p0, p1 = L("Tahmin hatası başta", "Prediction error at start"), \
        L("Tahmin hatası sonda", "Prediction error at end")
    rows = []
    for r in sorted(runs, key=lambda r: (r["run"], r["agent"], r["stopping"], r["model"])):
        s = read_json(r["dir"] / "summary.json")
        steps = read_jsonl(r["dir"] / "log.jsonl")
        rows.append({
            "Model": r["model"], L("Tür", "Kind"): model_role(cfg, r["model"]),
            L("Ajan", "Agent"): agent_name(r["agent"]),
            L("Durma kuralı", "Stopping rule"): stop_name(r["stopping"]), L("Tekrar", "Repeat"): r["run"] + 1,
            L("Durum", "Status"): L("bitti", "done") if s else L("çalışıyor", "running"),
            L("Deney sayısı", "Experiments"): len(steps),
            L("Bütçe", "Budget"): f"{s['budget_used']:g}/{s['budget']:g}" if s else
                (L(f"{steps[-1]['record']['remaining_budget']:g} kaldı",
                   f"{steps[-1]['record']['remaining_budget']:g} left") if steps else ""),
            e0: s["param_error_initial"] if s else None,
            e1: s["param_error_final"] if s else (steps[-1]["param_error"] if steps else None),
            p0: s["heldout_error_initial"] if s else None,
            p1: s["heldout_error_final"] if s else None,
            L("Neden durdu", "Why it stopped"): reason_name(s["stop_reason"]) if s else "",
            "LLM $": run_usd(r),
        })
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch",
                 column_config={k: st.column_config.NumberColumn(format="%.3f")
                                for k in (e0, e1, p0, p1)}
                 | {"LLM $": st.column_config.NumberColumn(format="$%.4f")})


# ------------------------------------------------------------------ Tek deneme
def single_run(cfg, runs):
    if not runs:
        no_runs()
        return
    latest = max(runs, key=lambda r: r["mtime"])
    c = st.columns(4)

    def pick(col, label, options, default, fmt=str, key=None):
        options = sorted(set(options), key=str)
        i = options.index(default) if default in options else 0
        return col.selectbox(label, options, index=i, format_func=fmt, key=key)

    agent = pick(c[0], L("Ajan", "Agent"), [r["agent"] for r in runs], latest["agent"],
                 agent_name, f"sr_agent_{LANG}")
    r1 = [r for r in runs if r["agent"] == agent]
    stop = pick(c[1], L("Durma kuralı", "Stopping rule"), [r["stopping"] for r in r1],
                latest["stopping"], stop_name, f"sr_stop_{LANG}")
    r2 = [r for r in r1 if r["stopping"] == stop]
    k = pick(c[2], L("Tekrar", "Repeat"), [r["run"] for r in r2], latest["run"], rep_name,
             key=f"sr_run_{LANG}_{REPEAT}")
    r3 = [r for r in r2 if r["run"] == k]
    model = pick(c[3], "Model", [r["model"] for r in r3], latest["model"],
                 lambda m: f"{m} ({model_role(cfg, m)})" if model_role(cfg, m) else m, f"sr_model_{LANG}")
    run = next(r for r in r3 if r["model"] == model)

    steps = read_jsonl(run["dir"] / "log.jsonl")
    summary = read_json(run["dir"] / "summary.json")
    state = read_json(run["dir"] / "agent_state.json") or {}
    lab = model_obj = mask = None
    if cfg:
        try:
            with st.spinner(L("Model yükleniyor...", "Loading the model...")):
                lab, model_obj, mask = load_task(str(res), model, k)
        except Exception as e:               # model files missing etc.: show the rest anyway
            st.warning(L(f"Model yüklenemedi, eğriler gösterilmeyecek: {e}",
                         f"Could not load the model, curves will not be shown: {e}"))

    # ---- top numbers
    usage = (summary or {}).get("llm_usage") or state.get("usage") or {}
    by_role = usage.get("by_role", {})
    err0 = summary["param_error_initial"] if summary else None
    guess0 = np.array(summary["initial_guess"]) if summary else None
    if lab is not None and guess0 is None:
        guess0 = initial_guess(cfg, lab, k)
    if err0 is None and guess0 is not None:
        from afr.runner import param_error
        err0 = param_error(guess0, lab.true_params, mask)
    err_now = steps[-1]["param_error"] if steps else err0
    c = st.columns(5)
    c[0].metric(L("Durum", "Status"),
                (L("bitti: ", "done: ") + reason_name(summary["stop_reason"])) if summary
                else L("çalışıyor", "running"))
    c[1].metric(L("Deney sayısı", "Experiments"), len(steps))
    if steps:
        rec = steps[-1]["record"]
        budget = (summary or {}).get("budget") or (lab.budget if lab else None)
        c[2].metric(L("Kalan bütçe", "Budget left"), f"{rec['remaining_budget']:g}" +
                    (f" / {budget:g}" if budget else ""))
    c[3].metric(L("Parametre hatası", "Parameter error"),
                f"{err_now:.3f}" if err_now is not None else "—",
                delta=f"{err_now - err0:+.3f}" if (err0 is not None and err_now is not None)
                else None, delta_color="inverse",
                help=error_help() + " " + L("Ok: başlangıca göre fark.",
                                            "Arrow: change since the start."))
    n_calls = sum(int(v.get("calls", 0)) for v in by_role.values())
    c[4].metric(L("Yapay zekâ çağrısı", "LLM calls"), n_calls,
                help=L("Maliyet", "Cost") + f": ${usage.get('total_usd', 0):.4f}")

    if state.get("plan"):
        with st.expander(L("📝 Planlayıcının başta yazdığı plan",
                           "📝 The plan the planner wrote at the start"), expanded=False):
            st.markdown(state["plan"])

    if by_role:
        st.markdown(L("**Yapay zekâ çağrıları ve token sayıları (rol başına)**",
                      "**LLM calls and token counts (per role)**"))
        st.caption(L("Token = modelin okuduğu/yazdığı kelime parçası. 'Önbellekten okunan' "
                     "tokenlar 10 kat ucuzdur.",
                     "Token = a piece of a word the model reads or writes. Tokens 'read from "
                     "cache' cost 10x less."))
        role_name = {"planner": L("Planlayıcı", "Planner"), "executor": L("Yürütücü", "Executor"),
                     "reflector": L("Reflektör", "Reflector")}
        st.dataframe(pd.DataFrame([{
            L("Rol", "Role"): role_name.get(r, r), L("Çağrı", "Calls"): v.get("calls", 0),
            L("Okunan token", "Input tokens"): v.get("input_tokens", 0),
            L("Önbellekten okunan", "Read from cache"): v.get("cache_read_input_tokens", 0),
            L("Önbelleğe yazılan", "Written to cache"): v.get("cache_creation_input_tokens", 0),
            L("Yazılan token", "Output tokens"): v.get("output_tokens", 0), "$": v.get("usd", 0)}
            for r, v in by_role.items()]), hide_index=True, width="stretch",
            column_config={"$": st.column_config.NumberColumn(format="$%.4f")})

    if not steps:
        st.info(L("Bu deneme henüz ilk deneyini almadı.", "This run has not bought its first "
                                                          "experiment yet."))
        return

    # ---- summary table (Yigit: table on top, cards below)
    st.subheader(L("Adımlar", "Steps"))
    c_err, c_chg = L("Hata sonrası", "Error after"), L("En büyük değişim", "Largest change")
    rows = []
    for s in steps:
        log = s.get("agent_log") or {}
        rows.append({
            L("Adım", "Step"): s["step"] + 1,
            L("Deney", "Experiment"): describe(s["record"]["experiment"]),
            L("Maliyet", "Cost"): s["record"]["cost"],
            L("Kalan bütçe", "Budget left"): s["record"]["remaining_budget"],
            c_err: s["param_error"],
            c_chg: 100 * (s["fit"].get("max_relative_change") or 0),
            L("Araç çağrısı", "Tool calls"): len(log.get("tool_calls", [])) or None,
            "LLM $": log.get("usd"), L("Gerekçe", "Reason"): short_reason(log.get("reason")),
        })
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch",
                 column_config={c_err: st.column_config.NumberColumn(format="%.3f"),
                                c_chg: st.column_config.NumberColumn(
                                    format="%.0f%%", help=L(
                                        "Bu deneyden sonra en çok değişen parametrenin yüzde "
                                        "değişimi.", "Percent change of the parameter that "
                                        "changed most after this experiment.")),
                                "LLM $": st.column_config.NumberColumn(format="$%.4f")})

    # ---- charts
    step_title = L("Adım (0 = başlangıç tahmini)", "Step (0 = starting guess)")
    g1, g2 = st.columns(2)
    with g1:
        st.markdown(L("**Parametre hatası, adım adım**", "**Parameter error, step by step**"))
        cs, ce = L("Adım", "Step"), L("Hata", "Error")
        df = pd.DataFrame({cs: [0] + [s["step"] + 1 for s in steps],
                           ce: [err0 if err0 is not None else np.nan]
                           + [s["param_error"] for s in steps]})
        st.altair_chart(alt.Chart(df).mark_line(point=True).encode(
            x=alt.X(f"{cs}:Q", axis=alt.Axis(tickMinStep=1), title=step_title),
            y=alt.Y(f"{ce}:Q", title=L("Parametre hatası", "Parameter error"),
                    scale=alt.Scale(zero=True)),
            tooltip=[cs, alt.Tooltip(ce, format=".3f")]), width="stretch")
        st.caption(error_help())
    with g2:
        st.markdown(L("**Her parametre gerçeğinden kaç kat uzak?**",
                      "**How many times off is each parameter?**"))
        if lab is not None:
            ids = model_obj.param_ids
            cs, cp, cr = L("Adım", "Step"), L("Parametre", "Parameter"), L("Oran", "Ratio")
            pts = []
            if guess0 is not None:
                pts += [{cs: 0, cp: p + ("" if mask[j] else " *"),
                         cr: guess0[j] / lab.true_params[j]} for j, p in enumerate(ids)]
            for s in steps:
                for j, (p, v) in enumerate(zip(ids, s["estimate"])):
                    pts.append({cs: s["step"] + 1, cp: p + ("" if mask[j] else " *"),
                                cr: v / lab.true_params[j]})
            df = pd.DataFrame(pts)
            band = alt.Chart(pd.DataFrame({"y": [1.0]})).mark_rule(strokeDash=[4, 4]).encode(y="y")
            lines = alt.Chart(df).mark_line(point=True).encode(
                x=alt.X(f"{cs}:Q", axis=alt.Axis(tickMinStep=1), title=step_title),
                y=alt.Y(f"{cr}:Q", scale=alt.Scale(type="log"),
                        title=L("tahmin / gerçek", "estimate / true")),
                color=alt.Color(f"{cp}:N", legend=alt.Legend(columns=2)),
                tooltip=[cp, cs, alt.Tooltip(cr, format=".3g")])
            st.altair_chart((lines + band).interactive(), width="stretch")
            st.caption(L("1 = tam doğru (kesik çizgi). 10 = 10 kat fazla, 0,1 = 10 kat az. "
                         "* = puanlanmayan (hiçbir deneyle bulunamayan) parametre. Grafiği "
                         "fareyle yakınlaştırabilir, çizgilerin üstüne gelip değerleri "
                         "görebilirsin.",
                         "1 = exactly right (dashed line). 10 = 10x too high, 0.1 = 10x too "
                         "low. * = not scored (no experiment can pin it down). Zoom with the "
                         "mouse; hover over a line to see its values."))

    # ---- cards
    st.subheader(L("Adım adım hikâye", "Step-by-step story"))
    for s in steps:
        log = s.get("agent_log") or {}
        rec = s["record"]
        title = L(f"Adım {s['step'] + 1}: {describe(rec['experiment'])} — maliyet {rec['cost']:g}, "
                  f"hata {s['param_error']:.3f}",
                  f"Step {s['step'] + 1}: {describe(rec['experiment'])} — cost {rec['cost']:g}, "
                  f"error {s['param_error']:.3f}")
        with st.expander(title):
            if log.get("reason"):
                st.markdown(L("**Ajanın gerekçesi:** ", "**The agent's reason:** ") + log["reason"])
            if run["agent"] == "llm_anon" and (log.get("reason") or "conversation" in log):
                st.caption(L("Bu ajan tür ve parametre adlarını gizli görür (sp1, par1 gibi); "
                             "gerekçede ve ara düşüncelerde bu gizli adlar geçer. Yukarıdaki "
                             "deney başlığı gerçek adları gösterir.",
                             "This agent sees species and parameter names hidden (like sp1, "
                             "par1); its reasons and thinking use these hidden names. The "
                             "experiment title above shows the real names."))
            if "conversation" in log:
                st.markdown(L("**Ajanın bu adımdaki ara düşünceleri ve araç kullanımı:**",
                              "**The agent's thinking and tool use in this step:**"))
                show_conversation(log["conversation"], log.get("calls", []))
            elif log.get("tool_calls"):
                st.markdown(L("**Kullandığı araçlar:** ", "**Tools it used:** ") + " → ".join(
                    tool_name(t) for t in log["tool_calls"]))
                st.caption(L("Bu koşuda ara düşünceler kaydedilmedi (sonraki koşularda olacak).",
                             "The thinking steps were not recorded in this run (later runs "
                             "have them)."))
            if "a_score_now" in log:
                st.markdown(L("A-optimal puanı", "A-optimal score") +
                            f": {log['a_score_now']:.3g} → {log['a_score_after']:.3g} " +
                            L("(küçük = daha az belirsizlik)", "(smaller = less uncertainty)"))
            f = s["fit"]
            chg, chi = 100 * f.get("max_relative_change", 0), f.get("chi2_per_point", float("nan"))
            agree = f.get("starts_agreeing", "?")
            st.markdown(L(f"**Uydurma sonucu:** en büyük değişim %{chg:.0f}, uyum (chi²/nokta) "
                          f"{chi:.2f}, aynı sonuca varan başlangıç {agree}",
                          f"**Fit result:** largest change {chg:.0f}%, fit (chi²/point) "
                          f"{chi:.2f}, starts reaching the same answer {agree}"))
            if model_obj is not None:
                measurement_chart(model_obj, rec, np.array(s["estimate"]))
    fin = state.get("finish_step_log")
    if fin or (summary and summary.get("stop_reason") == "agent_finished"):
        with st.expander(L("🏁 Ajanın bitirme kararı", "🏁 The agent's decision to finish")):
            st.markdown(L("**Gerekçe:** ", "**Reason:** ") +
                        str((fin or {}).get("finish_reason") or state.get("finished")))
            if fin and "conversation" in fin:
                show_conversation(fin["conversation"], fin.get("calls", []))


def show_conversation(conv: list[dict], calls: list[dict]):
    i_call = 0
    for m in conv:
        if m["role"] == "assistant":
            c = calls[i_call] if i_call < len(calls) else None
            i_call += 1
            if c:
                n_in = c["input_tokens"] + c["cache_read_input_tokens"] + c["cache_creation_input_tokens"]
                st.caption(L(f"Yapay zekâ çağrısı {i_call}: {n_in} token okudu, "
                             f"{c['output_tokens']} yazdı, ${c['usd']:.5f}",
                             f"LLM call {i_call}: read {n_in} tokens, wrote "
                             f"{c['output_tokens']}, ${c['usd']:.5f}"))
        for b in m["content"]:
            t = b.get("type")
            if t == "thinking" and b.get("text"):
                st.markdown(f"> 💭 *{b['text']}*")
            elif t == "text" and b.get("text"):
                st.markdown(("💬 " if m["role"] == "assistant" else "ℹ️ ") + b["text"])
            elif t == "tool_use":
                st.markdown(f"🔧 **{tool_name(b['name'])}** (`{b['name']}`) " +
                            L("çağrıldı:", "called:"))
                st.code(json.dumps(b.get("input"), indent=1, ensure_ascii=False), language="json",
                        wrap_lines=True)
            elif t == "tool_result":
                txt = b.get("content")
                try:
                    txt = json.dumps(json.loads(txt), indent=1, ensure_ascii=False)
                except (TypeError, ValueError):
                    pass
                st.markdown(L("↩️ Aracın cevabı", "↩️ The tool's answer") +
                            (L(" (hata)", " (error)") if b.get("is_error") else "") + ":")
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
    ct, cv, cs = L("Zaman", "Time"), L("Değer", "Value"), L("Tür", "Species")
    pts = pd.DataFrame([{ct: t, cv: v, cs: sp}
                        for t, row in zip(rec["times"], rec["values"])
                        for sp, v in zip(exp["measure"], row)])
    line = pd.DataFrame([{ct: t, cv: v, cs: sp}
                         for t, row in zip(dense, curve) for sp, v in zip(exp["measure"], row)])
    xs = alt.Scale(type="log") if early else alt.Scale()
    ch = (alt.Chart(line).mark_line().encode(
              x=alt.X(f"{ct}:Q", scale=xs), y=f"{cv}:Q", color=f"{cs}:N")
          + alt.Chart(pts).mark_point(filled=True, size=45).encode(
              x=alt.X(f"{ct}:Q", scale=xs), y=f"{cv}:Q", color=f"{cs}:N",
              tooltip=[cs, alt.Tooltip(ct, format=".3g"), alt.Tooltip(cv, format=".3g")]))
    st.altair_chart(ch.properties(height=260), width="stretch")
    st.caption(L("Noktalar: bu deneyde ölçülen (gürültülü) değerler. Çizgi: ajanın bu deneyden "
                 "sonraki tahminiyle modelin çizdiği eğri. Çizgi noktalardan geçiyorsa model "
                 "veriye oturmuş demektir.",
                 "Dots: the (noisy) values measured in this experiment. Line: the curve the "
                 "model draws with the agent's estimate after this experiment. If the line "
                 "goes through the dots, the model fits the data.")
               + (L(" Zaman ekseni logaritmik (başta sık ölçüm).",
                    " The time axis is logarithmic (dense early measurements).") if early else ""))


# --------------------------------------------------------------------- Dersler
def lessons_tab(cfg):
    base = res / "strategy"
    # The main agent keeps its lessons in strategy/<stop>/run<k>; every other
    # learning agent in strategy/<agent>/<stop>/run<k>.
    learners = ["llm"] + sorted(p.name for p in base.glob("llm_*") if p.is_dir())
    if len(learners) > 1:
        who = st.selectbox(L("Ajan", "Agent"), learners, format_func=agent_name,
                           key=f"ls_agent_{LANG}")
        if who != "llm":
            base = base / who
    chains = sorted(base.glob("*/run*/train_order.json"))
    if not chains:
        st.info(L("Henüz ders yazılmadı (ilk eğitim modeli bitince reflektör ilk dersleri yazar).",
                  "No lessons yet (the reflector writes the first ones when the first training "
                  "model ends)."))
        return
    c = st.columns(2)
    stops = sorted({p.parts[-3] for p in chains})
    stop = c[0].selectbox(L("Durma kuralı", "Stopping rule"), stops, format_func=stop_name,
                          key=f"ls_stop_{LANG}")
    ks = sorted({int(p.parts[-2][3:]) for p in chains if p.parts[-3] == stop
                 and (REPEAT is None or int(p.parts[-2][3:]) == REPEAT)})
    if not ks:
        st.info(L("Bu tekrar için henüz ders yok.", "No lessons yet for this repeat."))
        return
    k = c[1].selectbox(L("Tekrar", "Repeat"), ks, format_func=rep_name,
                       key=f"ls_run_{LANG}_{REPEAT}")
    d = base / stop / f"run{k}"
    order = read_json(d / "train_order.json") or []
    snaps = []                                    # (model, after_<m>.json content)
    # Two-pass agent: pass 1 notes are after_<m>_pass1.json, then pass 2 after_<m>.json.
    passes = ([f"{m}_pass1" for m in order] if (d / f"after_{order[0]}_pass1.json").exists()
              else []) if order else []
    seq = [m.replace("_pass1", L(" (1. tur)", " (pass 1)")) for m in passes + order]
    for m in passes + order:
        a = read_json(d / f"after_{m}.json")
        if a is None:
            break
        snaps.append((m.replace("_pass1", L(" (1. tur)", " (pass 1)")), a))
    waiting = L("bekliyor", "waiting")
    st.markdown(L("**Eğitim modellerinin sırası:** ", "**Order of the training models:** ") +
                " → ".join(f"**{m}**" if i < len(snaps) else f"{m} ({waiting})"
                           for i, m in enumerate(seq)))
    st.caption(L("Reflektör (ders yazan yapay zekâ) her eğitim modelinden sonra dersleri oylar: "
                 "+1 işe yaradı, −1 yanılttı, 0 bu modelde geçerli değildi. Puan 0'a inen ders "
                 "silinir. Test modellerinde dersler donar, değişmez.",
                 "After each training model the reflector (the LLM that writes lessons) votes "
                 "on every lesson: +1 helped, −1 misled, 0 did not apply. A lesson whose score "
                 "falls to 0 is removed. On test models the lessons are frozen."))
    if not snaps:
        st.info(L("İlk eğitim modeli henüz bitmedi.", "The first training model has not "
                                                      "finished yet."))
        return
    refl_usd = sum(float((a.get("usage") or {}).get("total_usd") or 0) for _, a in snaps)
    st.metric(L("Reflektör harcaması (bu zincir)", "Reflector spending (this chain)"),
              f"${refl_usd:.4f}")

    # ---- score table
    st.subheader(L("Puan tablosu", "Score table"))
    removed_word = L("silindi", "removed")
    all_ids = sorted({l["id"] for _, a in snaps for l in a["lessons"]})
    last = {l["id"]: l for l in snaps[-1][1]["lessons"]}
    c_text = L("Ders (son hâli)", "Lesson (latest wording)")
    rows = []
    for i in all_ids:
        row = {L("No", "No."): i, c_text: last[i]["text"] if i in last else ""}
        for m, a in snaps:
            l = next((x for x in a["lessons"] if x["id"] == i), None)
            row[L(f"{m} sonrası", f"after {m}")] = (
                "—" if l is None else (removed_word if l.get("removed") else str(l["score"])))
        rows.append(row)
    df = pd.DataFrame(rows)

    def color(v):
        if v == removed_word:
            return "background-color: #f8d7da"
        if v == "—":
            return "color: #999"
        return ""
    st.dataframe(df.style.map(color), hide_index=True, width="stretch",
                 column_config={c_text: st.column_config.TextColumn(width="large")})
    st.caption(L("— : ders o noktada henüz yoktu.", "— : the lesson did not exist yet."))

    # ---- per-model changes
    st.subheader(L("Model model değişiklikler", "Changes, model by model"))
    vote_word = L("Oy", "Vote")
    prev: dict[int, dict] = {}
    for m, a in snaps:
        with st.expander(L(f"{m} sonrası", f"After {m}"), expanded=(m == snaps[-1][0])):
            for l in sorted(a["lessons"], key=lambda x: x["id"]):
                votes = [h for h in l.get("history", []) if h.get("after") == m]
                vote_txt = "".join(f"\n\n**{vote_word} {int(h['vote']):+d}:** {h.get('why', '')}"
                                   for h in votes)
                was = prev.get(l["id"])
                if l.get("added") == m:
                    st.success(L(f"🆕 **Yeni ders {l['id']}:** ", f"🆕 **New lesson {l['id']}:** ")
                               + l["text"])
                elif l.get("removed") == m:
                    st.error(L(f"🗑️ **Silindi, ders {l['id']}:** ",
                               f"🗑️ **Removed, lesson {l['id']}:** ") + l["text"] + vote_txt +
                             (L("\n\n*Neden:* ", "\n\n*Why:* ") + l["why"]
                              if l.get("why") and not votes else ""))
                elif l.get("removed"):
                    continue                      # removed earlier: shown there
                elif was and was["text"] != l["text"]:
                    st.warning(L(f"✏️ **Yeniden yazıldı, ders {l['id']}** (puan {l['score']})"
                                 f"\n\n*Eski:* {was['text']}\n\n*Yeni:* {l['text']}",
                                 f"✏️ **Reworded, lesson {l['id']}** (score {l['score']})"
                                 f"\n\n*Old:* {was['text']}\n\n*New:* {l['text']}") + vote_txt)
                elif votes:
                    st.info(L(f"**Ders {l['id']}** (puan {l['score']}): ",
                              f"**Lesson {l['id']}** (score {l['score']}): ") + l["text"] + vote_txt)
            if a.get("reflector_answer", {}).get("error"):
                st.error(L("Reflektör bu modelde geçerli bir güncelleme veremedi; dersler aynı kaldı.",
                           "The reflector gave no valid update on this model; the lessons stayed "
                           "the same."))
        prev = {l["id"]: l for l in a["lessons"]}

    st.subheader(L("Ajanın şu an okuduğu ders listesi", "The lesson list the agent reads now"))
    act = sorted([l for l in snaps[-1][1]["lessons"] if not l.get("removed")],
                 key=lambda l: (-l["score"], l["id"]))
    st.markdown("\n".join(f"- ({L('puan', 'score')} {l['score']}) {l['text']}" for l in act))


body()
