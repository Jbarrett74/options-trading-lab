"""Tests for engine v2: the v1/v2 switch in engine.py and the fit in realopt/fit_v2.py.
Run: python3 -m pytest -q desk/lab/test_engine_v2.py

Synthetic data only. No real option data is read (pre-registration: expiries 2022+ are scored once, by the lead).
"""
import json
import os
import subprocess
import sys
from datetime import date

import numpy as np
import pandas as pd
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "realopt"))
import engine as E  # noqa: E402
import fit_v2 as F  # noqa: E402

# v1 outputs computed with engine.py BEFORE the v2 edit (float.hex, so the comparison is bit for bit).
V1_REF = json.loads(r'''{"model_iv": {"SPY": ["0x1.8d053acbcc38dp-4", "0x1.00a7beb8b8ee3p-3", "0x1.3f03a164291fbp-3", "0x1.6fdb9d9cb5878p-2", "0x1.a2e49b3c23a9dp-4", "0x1.375e9c6329cc7p+0", "0x1.73d57e3a0817ap-3", "0x1.aecc4dafacd46p-5", "-0x1.70ff465f28decp+4", "-0x1.43f2388f8bbc4p-6", "0x1.01faba827495cp+1", "-0x1.06cdd54718cdbp+0", "0x1.4152639eda4ebp+0", "-0x1.499220485d0cep-1", "0x1.e40f5aafbc54bp-3", "0x1.5e548fa78a858p+1", "0x1.8d053acbcc38dp-4", "0x1.0067b870b2fe3p-3", "0x1.3f03a164291fbp-3", "0x1.6f3ae4c17ea7dp-2", "0x1.a15508c45f57dp-4", "0x1.3751ef6d18cc1p+0", "0x1.7220d24b98979p-3", "0x1.aecc4dafacd46p-5", "-0x1.70e978c62e3a2p+4", "-0x1.cec7be83ea09dp-7", "0x1.030e221b47651p+1", "-0x1.0459016729139p+0", "0x1.487a440afaadbp+0", "-0x1.490b030e99b1cp-1", "0x1.030ff96f8fefdp-2", "0x1.66130f2345e20p+1"], "SPY_pa": ["0x1.403d8701ba74ep+4", "0x1.a8a531833bd81p-1", "0x1.f10b21324f73ap-7", "0x1.7c612f621a860p+0", "0x1.9ae4df551033dp-4", "0x1.8b97ef82a5134p+2", "0x1.20623e03e7c99p+2", "0x1.baaf5acbb3943p+4", "0x1.8d053acbcc38dp-4", "0x1.00a7beb8b8ee3p-3", "0x1.3f03a164291fbp-3", "0x1.6fdb9d9cb5878p-2", "0x1.a2e49b3c23a9dp-4", "0x1.375e9c6329cc7p+0", "0x1.73d57e3a0817ap-3", "0x1.aecc4dafacd46p-5", "-0x1.70ff465f28decp+4", "-0x1.43f2388f8bbc4p-6", "0x1.01faba827495cp+1", "-0x1.06cdd54718cdbp+0", "0x1.4152639eda4ebp+0", "-0x1.499220485d0cep-1", "0x1.e40f5aafbc54bp-3", "0x1.5e548fa78a858p+1", "0x1.4000000000000p+4", "0x0.0p+0", "0x0.0p+0", "0x0.0p+0", "0x0.0p+0", "0x0.0p+0", "0x0.0p+0", "0x1.e000000000000p+4"], "QQQ": ["0x1.294813ca303c8p-3", "0x1.801c0a3873deap-3", "0x1.de054fe2b2588p-3", "0x1.0241541c1c5a4p-1", "0x1.52ca307fd27f5p-3", "0x1.c2638b9f2229ep+0", "0x1.1d51ba60b283ep-2", "0x1.436f6d008ff8cp-4", "-0x1.ece1d54c74d23p+3", "-0x1.06ab3c7868825p-6", "0x1.57746a21c494bp+0", "-0x1.616f9ab3af563p-1", "0x1.a5f57972dfe13p-1", "-0x1.b8abe5b8493b1p-2", "0x1.322bf265c3b39p-3", "0x1.cc1c48977bc30p+0", "0x1.294813ca303c8p-3", "0x1.7fce35c4ccab3p-3", "0x1.ddf91128a9a3ap-3", "0x1.01d70e35a616dp-1", "0x1.5122c21b100eap-3", "0x1.c253067f8dd35p+0", "0x1.1c392e1366080p-2", "0x1.42f45ac33ef5ap-4", "-0x1.ecbe79b87926ap+3", "-0x1.773dc419b93f7p-7", "0x1.593308916ac01p+0", "-0x1.5d73d87c86b63p-1", "0x1.b19032454baf6p-1", "-0x1.b7d0c8fc06164p-2", "0x1.4dcaf6b98a77bp-3", "0x1.d8ab43f5f7beap+0"], "QQQ_pa": ["0x1.404c45ce0af3bp+4", "0x1.3f42f9cb53b8ep+0", "0x1.a1ecd591e59a9p-3", "0x1.8a33a9fdd64acp+1", "0x1.61b04f5c68ba7p-1", "0x1.77b5ffdfe3fa0p+3", "0x1.f9a706df8da57p+2", "0x1.b3dfee52a622ep+4", "0x1.294813ca303c8p-3", "0x1.801c0a3873deap-3", "0x1.de054fe2b2588p-3", "0x1.0241541c1c5a4p-1", "0x1.52ca307fd27f5p-3", "0x1.c2638b9f2229ep+0", "0x1.1d51ba60b283ep-2", "0x1.436f6d008ff8cp-4", "-0x1.ece1d54c74d23p+3", "-0x1.06ab3c7868825p-6", "0x1.57746a21c494bp+0", "-0x1.616f9ab3af563p-1", "0x1.a5f57972dfe13p-1", "-0x1.b8abe5b8493b1p-2", "0x1.322bf265c3b39p-3", "0x1.cc1c48977bc30p+0", "0x1.4000000000000p+4", "0x0.0p+0", "0x0.0p+0", "0x0.0p+0", "0x0.0p+0", "0x0.0p+0", "0x0.0p+0", "0x1.e000000000000p+4"], "IWM": ["0x1.96346a0546348p-4", "0x1.06927f50d1bccp-3", "0x1.4664db2a64057p-3", "0x1.76cf977c7ff65p-2", "0x1.ae487a6321383p-4", "0x1.3ddb09b2664b1p+0", "0x1.7d001a277a139p-3", "0x1.b8c385862b8efp-5", "-0x1.68a77453f31f6p+4", "-0x1.3c9f29dc67e5cp-6", "0x1.f84aff2b7f7dbp+0", "-0x1.00dcad59c8afbp+0", "0x1.3a0e8599f02a1p+0", "-0x1.421e83289d357p-1", "0x1.d91d87ad2502dp-3", "0x1.5668c9a55fec6p+1", "0x1.96346a0546348p-4", "0x1.065276df3a86dp-3", "0x1.4664db2a64057p-3", "0x1.762de22abfca6p-2", "0x1.aca532adc212bp-4", "0x1.3dce4c8429428p+0", "0x1.7b49d754a1678p-3", "0x1.b8c385862b8efp-5", "-0x1.689224ee3d1eep+4", "-0x1.c451173adb762p-7", "0x1.fa655a2eb6dc6p+0", "-0x1.fcec227b552f0p-1", "0x1.410cfaccafb34p+0", "-0x1.419a73ff5edabp-1", "0x1.fa68f38702133p-3", "0x1.5dfa76151a9cdp+1"], "IWM_pa": ["0x1.403d8701ba74ep+4", "0x1.b2adda6c60b22p-1", "0x1.2c0b292797a15p-6", "0x1.8e09ed4b5fe38p+0", "0x1.d673c912ed978p-4", "0x1.9b75eb053df54p+2", "0x1.2a05e015fcf67p+2", "0x1.baaf731144778p+4", "0x1.96346a0546348p-4", "0x1.06927f50d1bccp-3", "0x1.4664db2a64057p-3", "0x1.76cf977c7ff65p-2", "0x1.ae487a6321383p-4", "0x1.3ddb09b2664b1p+0", "0x1.7d001a277a139p-3", "0x1.b8c385862b8efp-5", "-0x1.68a77453f31f6p+4", "-0x1.3c9f29dc67e5cp-6", "0x1.f84aff2b7f7dbp+0", "-0x1.00dcad59c8afbp+0", "0x1.3a0e8599f02a1p+0", "-0x1.421e83289d357p-1", "0x1.d91d87ad2502dp-3", "0x1.5668c9a55fec6p+1", "0x1.4000000000000p+4", "0x0.0p+0", "0x0.0p+0", "0x0.0p+0", "0x0.0p+0", "0x0.0p+0", "0x0.0p+0", "0x1.e000000000000p+4"]}, "price_leg": [{"mid": "0x1.c15de0c8e6782p+0", "bid": "0x1.bae147ae147aep+0", "ask": "0x1.c7ae147ae147bp+0", "iv": "0x1.1f13ee14c3425p-3", "half": "0x1.14bd54de24476p-6", "z": "-0x1.a602b60561f17p-2", "tau": "0x1.2fb2243d0498ep+3", "vix": "0x1.018411c166e3cp+4"}, {"mid": "0x1.7482d6e36f637p+1", "bid": "0x1.70a3d70a3d70ap+1", "ask": "0x1.7851eb851eb85p+1", "iv": "0x1.d14ab5ba340ddp-4", "half": "0x1.a4a3ba21baf7dp-6", "z": "0x1.29233c5dd6e77p-2", "tau": "0x1.08555f0c2cb2cp+5", "vix": "0x1.018411c166e3cp+4"}, {"mid": "0x1.4cef92e2111e0p-2", "bid": "0x1.3d70a3d70a3d7p-2", "ask": "0x1.5c28f5c28f5c3p-2", "iv": "0x1.4460c4bcfcb01p-3", "half": "0x1.22cb8351978efp-7", "z": "-0x1.72c2f118ceb28p+0", "tau": "0x1.3001d24861840p+3", "vix": "0x1.def49bb1ba4a9p+3"}, {"mid": "0x1.4c957e33b68a9p-1", "bid": "0x1.3d70a3d70a3d7p-1", "ask": "0x1.5c28f5c28f5c3p-1", "iv": "0x1.50625a6ecaa4ep-3", "half": "0x1.55bda8fcc4a10p-6", "z": "0x1.fbd10ba4a3421p-2", "tau": "0x1.0000000000000p+2", "vix": "0x1.e9fd913003228p+3"}], "sim_pnl": ["-0x1.8a3d70a3d70a4p+1", "-0x1.e428f5c28f5c3p+7", "0x1.56b851eb851ecp+5"], "pick_strike": "0x1.0800000000000p+8"}''')

TRUE_ATM = {"a": {"SPY": -0.35, "QQQ": -0.10, "IWM": 0.05}, "b": {"SPY": 0.70, "QQQ": 0.60, "IWM": 0.55},
            "c": {"SPY": 0.25, "QQQ": 0.30, "IWM": 0.35}, "d": -0.04, "e": -0.12}
ALT_SMILE = {"s1": -0.20, "s1_term": -0.02, "s2_put": 0.01, "s2_call": 0.05}


@pytest.fixture(autouse=True)
def _reset():
    yield
    E.set_iv_model("v1")
    E.set_params_v2(None)


# ------------------------------------------------------------------------------------------ v1 unchanged
def _v1_outputs():
    out = {}
    S = np.array([270.0, 270.0, 270.0, 150.0, 150.0, 300.0, 300.0, 300.0])
    K = np.array([250.0, 270.0, 285.0, 140.0, 160.0, 280.0, 305.0, 330.0])
    tau = np.array([0.4, 1.0, 5.0, 15.0, 30.0, 2.5, 21.0, 44.0])
    V = np.array([12.0, 15.5, 22.0, 35.0, 18.0, 80.0, 25.0, 9.5])
    T = tau / 252.0 * 1.4
    mi = {}
    for tk in ("SPY", "QQQ", "IWM"):
        iv, z = E.model_iv(tk, S, K, tau, V, T)
        iv2, z2 = E.model_iv(tk, S, K, tau, V)
        mi[tk] = [float(x).hex() for x in np.r_[iv, z, iv2, z2]]
        pa = E._price_arrays(tk, S, K, np.array([True, False] * 4), tau, T, V)
        mi[tk + "_pa"] = [float(x).hex() for a in pa for x in np.ravel(a)]
    out["model_iv"] = mi
    pl = []
    for tk, s, k, cp, when, ex in [("SPY", 270.5, 268, "P", (date(2019, 3, 4), "10:07"), date(2019, 3, 15)),
                                   ("SPY", 270.5, 275, "C", (date(2019, 3, 4), "15:30"), date(2019, 4, 18)),
                                   ("IWM", 155.0, 150, "P", (date(2019, 3, 4), "10:00"), date(2019, 3, 15)),
                                   ("QQQ", 170.0, 172, "C", date(2019, 3, 4), date(2019, 3, 8))]:
        d = E.price_leg(tk, s, k, cp, when, ex)
        pl.append({kk: float(v).hex() for kk, v in d.items()})
    out["price_leg"] = pl
    sims = []
    for args, kw in [(("SPY", date(2019, 3, 4), date(2019, 3, 8), 270, 269, "P"), dict(tp=0.40, sl=0.25)),
                     (("IWM", date(2019, 3, 4), date(2019, 3, 15), 155, 158, "C"), dict()),
                     (("QQQ", date(2019, 3, 4), date(2019, 3, 15), 170, 165, "P"), dict(exit_date=3))]:
        sims.append(float(E.simulate_vertical(*args, **kw)["pnl"]).hex())
    out["sim_pnl"] = sims
    out["pick_strike"] = float(E.pick_strike("SPY", 270.5, date(2019, 3, 15), (date(2019, 3, 4), "10:07"),
                                             "P", 0.2)).hex()
    return out


def test_default_is_v1():
    assert E.IV_MODEL == "v1"


def test_v1_bit_identical_to_pre_edit():
    E.set_iv_model("v1")
    assert _v1_outputs() == V1_REF


def test_v1_restored_after_v2():
    E.set_params_v2({"atm": TRUE_ATM, "smile": F.v1_smile()})
    E.set_iv_model("v2")
    E.price_leg("SPY", 270.5, 268, "P", (date(2019, 3, 4), "10:07"), date(2019, 3, 15))
    E.set_iv_model("v1")
    assert _v1_outputs() == V1_REF


def test_old_engine_tests_pass():
    r = subprocess.run([sys.executable, "-m", "pytest", "-q", os.path.join(HERE, "test_engine.py")],
                       capture_output=True, text=True, timeout=900)
    assert r.returncode == 0, r.stdout[-2000:]


# ------------------------------------------------------------------------------------------ v2 engine mode
def test_bad_model_name():
    with pytest.raises(ValueError):
        E.set_iv_model("v3")


def test_rv20_definition_and_no_lookahead():
    d = date(2019, 3, 4)
    c = E._daily("IWM").close
    before = c[c.index < d].astype(float).values[-21:]
    want = np.std(np.diff(np.log(before)), ddof=1) * np.sqrt(252)
    assert E.rv20_prev("IWM", d) == pytest.approx(want, rel=1e-12)
    upto = c[c.index <= d].astype(float).values[-21:]
    assert E.rv20_close("IWM", d) == pytest.approx(np.std(np.diff(np.log(upto)), ddof=1) * np.sqrt(252), rel=1e-12)
    prev = max(x for x in c.index if x < d)
    assert E.rv20_prev("IWM", d) == E.rv20_close("IWM", prev)
    arr = E.rv20_prev("IWM", [d, date(2019, 3, 5)])
    assert arr[0] == E.rv20_prev("IWM", d) and arr[1] == E.rv20_close("IWM", d)


def test_v2_needs_date_or_rv():
    E.set_params_v2({"atm": TRUE_ATM, "smile": F.v1_smile()})
    E.set_iv_model("v2")
    with pytest.raises(ValueError):
        E.model_iv("SPY", 270.0, 270.0, 5.0, 15.0)
    s_d, _ = E.model_iv("SPY", 270.0, 270.0, 5.0, 15.0, d=date(2019, 3, 4))
    s_r, _ = E.model_iv("SPY", 270.0, 270.0, 5.0, 15.0, rv20=E.rv20_prev("SPY", date(2019, 3, 4)))
    assert float(s_d) == float(s_r)


def test_v2_atm_formula_and_engine_paths():
    E.set_params_v2({"atm": TRUE_ATM, "smile": F.v1_smile()})
    E.set_iv_model("v2")
    rv = 0.15
    s, z = E.model_iv("IWM", 150.0, 150.0 * np.exp((E.R - E.Q["IWM"]) * 21 / 252), 21.0, 20.0, 21 / 252, rv20=rv)
    want = np.exp(TRUE_ATM["a"]["IWM"] + TRUE_ATM["b"]["IWM"] * np.log(0.2) + TRUE_ATM["c"]["IWM"] * np.log(rv))
    assert float(z) == pytest.approx(0.0, abs=1e-12)
    assert float(s) == pytest.approx(want, rel=1e-12)
    # price_leg, pick_strike and the simulator run in v2 mode and give sane numbers
    p = E.price_leg("IWM", 155.0, 150, "P", (date(2019, 3, 4), "10:00"), date(2019, 3, 15))
    assert 0 < p["mid"] < 5 and p["bid"] <= p["mid"] <= p["ask"]
    k = E.pick_strike("SPY", 270.5, date(2019, 3, 15), (date(2019, 3, 4), "10:07"), "P", 0.2)
    assert 250 < k < 270
    r = E.simulate_vertical("QQQ", date(2019, 3, 4), date(2019, 3, 15), 170, 165, "P", exit_date=3)
    assert r["ok"] and abs(r["pnl"]) < 500
    # a ticker missing from the v2 params is an error, never a silent v1 fallback
    E.set_params_v2({"atm": {**TRUE_ATM, "a": {"SPY": -0.3}}, "smile": F.v1_smile()})
    with pytest.raises(ValueError):
        E.model_iv("IWM", 150.0, 150.0, 5.0, 20.0, rv20=0.2)


# ------------------------------------------------------------------------------------------ synthetic fit
def synth(smile, n_dates=150, seed=1, year0=2018, noise=0.01):
    """Synthetic real-close points from known ATM coefficients and smile (engine forward and pricing)."""
    rng = np.random.default_rng(seed)
    rows = []
    for tk, S0 in (("SPY", 270.0), ("QQQ", 160.0), ("IWM", 150.0)):
        for i in range(n_dates):
            v = float(np.exp(rng.normal(np.log(18), 0.35)))
            rv = float(v / 100 * np.exp(rng.normal(-0.1, 0.3)))
            tau = float(rng.choice([1.0, 5.0, 15.0, 30.0]))
            T = tau / 252 * 1.45
            S = S0 * np.exp(rng.normal(0, 0.1))
            Fw = S * np.exp((E.R - E.Q[tk]) * T)
            x = np.log(tau / 21)
            atm = float(E.v2_atm({"atm": TRUE_ATM}, tk, v, rv, tau))
            y = year0 + i % 4
            for zt in (-0.4, -0.1, 0.0, 0.2, 0.45, -2.0, -1.2, 0.9, 1.6):
                K = Fw * np.exp(zt * atm * np.sqrt(tau / 252))
                iv = atm * float(E.smile_mult(zt, x, smile)) * np.exp(rng.normal(0, noise))
                call = K >= Fw
                sd = iv * np.sqrt(tau / 252)
                close = float(E._black(Fw, K, sd, np.exp(-E.R * T), call))
                v1_iv, _ = E.model_iv(tk, S, K, tau, v, T)
                v1_mid = float(E._price_arrays(tk, np.array(S), np.array(K), np.array(call), np.array(tau),
                                               np.array(T), np.array(v))[0])
                rows.append(dict(ticker=tk, expiry=f"{y}-06-15", sample_date=f"{y}-05-{i:03d}",
                                 type="C" if call else "P", strike=K, close=close, spot=S, fwd=Fw, fwd_src="parity",
                                 tau=tau, T_cal=T, vix=v, iv=iv, z=np.log(K / Fw) / sd, v1_iv=float(v1_iv),
                                 v1_mid=v1_mid, usable=True, rv20=rv))
    return pd.DataFrame(rows)


def _check_atm(atm, tol_a=0.12, tol=0.03):
    for t in ("SPY", "QQQ", "IWM"):
        assert atm["a"][t] == pytest.approx(TRUE_ATM["a"][t], abs=tol_a)
        assert atm["b"][t] == pytest.approx(TRUE_ATM["b"][t], abs=tol)
        assert atm["c"][t] == pytest.approx(TRUE_ATM["c"][t], abs=tol)
    assert atm["d"] == pytest.approx(TRUE_ATM["d"], abs=0.01)
    assert atm["e"] == pytest.approx(TRUE_ATM["e"], abs=0.02)


def test_fit_atm_recovers_coefficients():
    P = F.prep(synth(F.v1_smile()))
    atm, rep = F.fit_atm(P, F.v1_smile())
    _check_atm(atm)
    i = rep["names"].index("b_SPY")
    assert 0 < rep["se_cluster"][i] < 0.05 and 0 < rep["se"][i] < 0.05
    assert rep["n_dropped"] == int(np.floor(0.02 * P.atm.sum()))


def test_fit_all_recovers_refit_smile():
    P = F.prep(synth(ALT_SMILE, n_dates=100, noise=0.003))
    p2, _, n_otm = F.fit_all(P, refit_smile=True)
    assert n_otm > 0
    for k, v in ALT_SMILE.items():
        assert p2["smile"][k] == pytest.approx(v, abs=0.02), k
    _check_atm(p2["atm"])


def test_fit_cli_ignores_2022_plus_and_check_never_writes(tmp_path, capsys):
    pre = synth(F.v1_smile(), n_dates=80)
    post = synth(F.v1_smile(), n_dates=20, seed=7, year0=2023)
    post["iv"] = post.iv * 3.0  # poison: if the fit saw these rows, the coefficients would be far off
    post["close"] = post.close * 3.0
    pts = tmp_path / "pts.csv"
    pd.concat([pre, post]).to_csv(pts, index=False)
    out = tmp_path / "p2.json"
    F.main(["--points", str(pts), "--out", str(out)])
    p2 = json.loads(out.read_text())
    _check_atm(p2["atm"])
    assert p2["fit_info"]["expiry_years"] == ["2018", "2019", "2020", "2021"]
    assert "LEAVE-ONE-EXPIRY-YEAR-OUT" in capsys.readouterr().out
    before = sorted(os.listdir(tmp_path)), out.stat().st_mtime_ns
    F.main(["--check", "--points", str(pts), "--params", str(out)])
    txt = capsys.readouterr().out
    assert "CHECK" in txt and "iv_medAE_v2" in txt
    assert (sorted(os.listdir(tmp_path)), out.stat().st_mtime_ns) == before
    assert E.IV_MODEL == "v1"


def test_fit_refuses_to_write_v1_params():
    with pytest.raises(SystemExit):
        F.main(["--out", E.PARAMS_PATH])
