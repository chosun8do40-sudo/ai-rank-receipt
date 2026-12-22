/* AI 1위 영수증 — 계산 엔진 (브라우저·Node 공용, 의존성 없음)
 *
 * build.py의 Python 계산과 같은 결과가 나오도록 동일한 규칙을 사용한다.
 * 금액 단위: 원, 비율 단위: % (0.10 = 0.1%)
 */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) {
    module.exports = factory();
  } else {
    root.Calculator = factory();
  }
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict';

  var TAX_RATE = 0.154;
  var EPS = 1e-7;

  function floorWon(x) {
    return Math.floor(x + EPS);
  }

  function num(v, fallback) {
    var n = typeof v === 'number' ? v : parseFloat(String(v == null ? '' : v).replace(/[^0-9.\-]/g, ''));
    if (!isFinite(n)) return fallback || 0;
    return n;
  }

  var DEFAULTS = {
    card: {
      total: 1200000,
      utility: 150000,
      fuel: 300000,
      mart: 250000,
      convenience: 100000,
      overseas: 150000,
      mileValue: 10,
      fuelPrice: 1700
    },
    bank: {
      principal: 10000000,
      months: 12,
      prefer: true
    }
  };

  /* 첫 화면 '지금 바로 골라 보는 내 상황' 칩 4종.
     카드 조건과 파킹통장 조건을 한 번에 넣어 통합 지갑(카드+파킹통장) 합산 순이익을 계산한다. */
  var SCENARIOS = [
    {
      id: 'commute',
      label: '자차 출퇴근 직장인',
      detail: '주유 30만·월 120만',
      card: { total: 1200000, utility: 150000, fuel: 300000, mart: 250000, convenience: 100000, overseas: 150000, mileValue: 10, fuelPrice: 1700 },
      bank: { principal: 10000000, months: 12, prefer: true }
    },
    {
      id: 'travel',
      label: '해외여행·직구 준비',
      detail: '해외결제 50만·월 100만',
      card: { total: 1000000, utility: 80000, fuel: 0, mart: 150000, convenience: 70000, overseas: 500000, mileValue: 10, fuelPrice: 1700 },
      bank: { principal: 3000000, months: 6, prefer: true }
    },
    {
      id: 'parking',
      label: '목돈 1,000만 원 파킹 대기',
      detail: '1,000만·12개월·우대 충족',
      card: { total: 1200000, utility: 150000, fuel: 300000, mart: 250000, convenience: 100000, overseas: 150000, mileValue: 10, fuelPrice: 1700 },
      bank: { principal: 10000000, months: 12, prefer: true }
    },
    {
      id: 'firstcard',
      label: '사회초년생 첫 카드',
      detail: '월 50만·첫 파킹 100만',
      card: { total: 500000, utility: 60000, fuel: 0, mart: 120000, convenience: 80000, overseas: 40000, mileValue: 10, fuelPrice: 1700 },
      bank: { principal: 1000000, months: 12, prefer: true }
    }
  ];

  /* 주소(쿼리스트링)에 저장·복원하는 조건 필드와 허용 범위 [min, max] */
  var CARD_QUERY_FIELDS = {
    total: [0, 5000000],
    utility: [0, 1000000],
    fuel: [0, 1000000],
    mart: [0, 1500000],
    convenience: [0, 500000],
    overseas: [0, 2000000],
    mileValue: [1, 100],
    fuelPrice: [500, 5000]
  };
  var BANK_QUERY_FIELDS = {
    principal: [0, 5000000000],
    months: [1, 120]
  };

  /* ------------------------------- 신용카드 ------------------------------- */

  function calcMrLife(s, p) {
    var lines = [];
    var t = s.effectiveTotal;
    if (t < p.threshold) {
      return { qualified: false, monthly: 0, lines: [{ label: '전월 이용금액 30만원 미만 — 할인 없음', amount: 0 }] };
    }
    var bucket = null;
    for (var i = 0; i < p.buckets.length; i++) {
      var b = p.buckets[i];
      if (t >= b.min && (b.max === null || t < b.max)) { bucket = b; break; }
    }
    if (!bucket) bucket = p.buckets[p.buckets.length - 1];

    var util = Math.min(s.utility * p.util_rate, p.util_tx_cap, bucket.util_cap);
    var conv = Math.min(s.convenience * p.conv_rate, p.conv_month_cap, bucket.time_cap);
    var mart = Math.min(s.mart * p.mart_rate, p.mart_tx_cap);
    var fuelBase = Math.min(s.fuel, p.fuel_month_base);
    var fuel = fuelBase * (p.fuel_per_liter / s.fuelPrice);
    var weekend = Math.min(mart + fuel, bucket.weekend_cap);

    util = floorWon(util); conv = floorWon(conv); weekend = floorWon(weekend);

    if (util > 0) lines.push({ label: '공과금 10% 할인 (월 1회·1회 5만원 상한)', amount: util });
    if (conv > 0) lines.push({ label: 'TIME 할인 10% — 편의점', amount: conv });
    if (weekend > 0) lines.push({ label: '주말 할인 — 마트 10%·주유 리터당 60원', amount: weekend });
    if (!lines.length) lines.push({ label: '할인 대상 지출 없음', amount: 0 });
    lines.push({ label: '적용 구간: ' + (bucket.max === null ? (bucket.min / 10000) + '만원 이상' : (bucket.min / 10000) + '만~' + (bucket.max / 10000) + '만 미만'), amount: null });

    var monthly = util + conv + weekend;
    return { qualified: true, monthly: monthly, lines: lines };
  }

  function calcDeepOil(s, p) {
    var lines = [];
    var perf = p.exclude_fuel_from_perf ? Math.max(0, s.effectiveTotal - s.fuel) : s.effectiveTotal;
    if (perf < p.threshold) {
      return { qualified: false, monthly: 0, lines: [{ label: '전월 이용금액 30만원 미만 — 할인 없음 (주유비는 실적 제외)', amount: 0 }] };
    }
    var limit = perf >= p.limit_high_from ? p.limit_high : p.limit_low;
    var fuel = floorWon(Math.min(s.fuel, limit) * p.fuel_rate);
    var life = floorWon(Math.min(s.convenience, limit) * p.life_rate);

    if (fuel > 0) lines.push({ label: '주유 10% — 선택 정유사 1곳 (월 이용금액 한도 ' + (limit / 10000) + '만원)', amount: fuel });
    if (life > 0) lines.push({ label: '생활 5% — 편의점 (월 이용금액 한도 ' + (limit / 10000) + '만원)', amount: life });
    if (!lines.length) lines.push({ label: '할인 대상 지출 없음', amount: 0 });
    lines.push({ label: '적용 구간: 실적 ' + (perf / 10000).toFixed(0) + '만원 (주유 제외)', amount: null });

    return { qualified: true, monthly: fuel + life, lines: lines };
  }

  function calcSamsung(s, p) {
    var lines = [];
    var eligible = Math.max(0, s.effectiveTotal - (p.utility_excluded ? s.utility : 0));
    var baseMiles = Math.floor(eligible / 1000);
    var domExtra = Math.floor((s.fuel + s.convenience) / 1000);
    var ovsExtra = Math.floor(s.overseas / 1000);
    var pickOverseas = ovsExtra > domExtra;
    var extraRaw = pickOverseas ? ovsExtra : domExtra;
    var extra = Math.min(extraRaw, p.extra_month_cap);
    var totalMiles = baseMiles + extra;
    var benefit = floorWon(totalMiles * s.mileValue);

    lines.push({ label: '기본 적립 ' + baseMiles.toLocaleString('ko-KR') + '마일 × ' + s.mileValue + '원', amount: floorWon(baseMiles * s.mileValue) });
    if (extra > 0) {
      lines.push({
        label: '특별 적립 ' + extra.toLocaleString('ko-KR') + '마일 (' + (pickOverseas ? '해외형' : '국내형 — 주유·편의점') + ', 월 2,000마일 한도)',
        amount: floorWon(extra * s.mileValue)
      });
    }
    lines.push({ label: '적립 대상 금액: 월 ' + eligible.toLocaleString('ko-KR') + '원 (공과금 제외)', amount: null });
    return { qualified: true, monthly: benefit, lines: lines, extra: { miles: totalMiles } };
  }

  function calcHana(s, p) {
    var lines = [];
    var eligible = Math.max(0, s.effectiveTotal - (p.utility_excluded ? s.utility : 0));
    var domestic = Math.max(0, eligible - s.overseas);
    var domReward = floorWon(domestic * p.domestic_rate);
    var creditOverseas = Math.min(s.overseas * p.overseas_rate, p.overseas_month_cap) - s.overseas * p.fx_fee_rate;
    var fxWaiver = s.overseas * p.fx_fee_rate;
    var useCredit = creditOverseas >= fxWaiver;
    var overseasBenefit = floorWon(Math.max(0, useCredit ? creditOverseas : fxWaiver));

    if (domReward > 0) lines.push({ label: '국내 가맹점 1.0% 하나머니 적립', amount: domReward });
    if (overseasBenefit > 0) {
      lines.push({
        label: useCredit
          ? '해외 3% 적립 − 해외 이용수수료 1.2% (신용결제 설정 · 통합 월 5만 하나머니 한도)'
          : '외화 하나머니 결제 — 해외 이용수수료 1.2% 면제 (적립 없음)',
        amount: overseasBenefit
      });
    }
    if (!lines.length) lines.push({ label: '적립 대상 지출 없음', amount: 0 });
    lines.push({ label: '적립 대상 금액: 월 ' + eligible.toLocaleString('ko-KR') + '원 (공과금 제외)', amount: null });
    return { qualified: true, monthly: domReward + overseasBenefit, lines: lines };
  }

  function calcHyundai(s, p) {
    var eligible = Math.max(0, s.effectiveTotal - (p.utility_excluded ? s.utility : 0));
    var benefit = floorWon(eligible * p.rate);
    return {
      qualified: true,
      monthly: benefit,
      lines: [
        { label: '국내외 가맹점 0.8% 청구 할인', amount: benefit },
        { label: '할인 대상 금액: 월 ' + eligible.toLocaleString('ko-KR') + '원 (공과금 제외 · 한도 없음)', amount: null }
      ]
    };
  }

  function calcSolCheck(s, p) {
    var lines = [];
    var domesticPerf = Math.max(0, s.effectiveTotal - s.utility - s.overseas);
    var qualified = domesticPerf >= p.domestic_threshold;
    var conv = qualified ? floorWon(Math.min(s.convenience * p.conv_rate, p.conv_month_cap)) : 0;
    var fx = floorWon(s.overseas * p.fx_fee_saved);

    if (fx > 0) lines.push({ label: '해외 결제 수수료 1.2% 면제 (상시 · 실적 무관)', amount: fx });
    if (conv > 0) lines.push({ label: '국내 편의점 5% (상시 · 전월 국내 30만원 이상 · 월 3,000원 한도)', amount: conv });
    if (!qualified && fx === 0) lines.push({ label: '적용되는 혜택 없음', amount: 0 });
    lines.push({
      label: '전월 국내 이용금액: ' + domesticPerf.toLocaleString('ko-KR') + '원 — ' + (qualified ? '30만원 충족' : '30만원 미만 (국내 혜택 없음)'),
      amount: null
    });
    return { qualified: qualified, monthly: conv + fx, lines: lines };
  }

  var CARD_CALC = {
    'shinhan-mr-life': calcMrLife,
    'shinhan-deep-oil': calcDeepOil,
    'samsung-mileage-platinum': calcSamsung,
    'hana-travlog': calcHana,
    'hyundai-zero-edition3': calcHyundai,
    'shinhan-sol-travel-check': calcSolCheck
  };

  function normalizeCardInput(input) {
    var d = DEFAULTS.card;
    var src = input || {};
    var total = Math.max(0, num(src.total, d.total));
    var utility = Math.max(0, num(src.utility, d.utility));
    var fuel = Math.max(0, num(src.fuel, d.fuel));
    var mart = Math.max(0, num(src.mart, d.mart));
    var convenience = Math.max(0, num(src.convenience, d.convenience));
    var overseas = Math.max(0, num(src.overseas, d.overseas));
    var mileValue = Math.max(1, num(src.mileValue, d.mileValue));
    var fuelPrice = Math.max(500, num(src.fuelPrice, d.fuelPrice));

    var sumCats = utility + fuel + mart + convenience + overseas;
    var effectiveTotal = Math.max(total, sumCats);
    var other = Math.max(0, effectiveTotal - sumCats);

    return {
      total: total,
      utility: utility,
      fuel: fuel,
      mart: mart,
      convenience: convenience,
      overseas: overseas,
      mileValue: mileValue,
      fuelPrice: fuelPrice,
      sumCats: sumCats,
      effectiveTotal: effectiveTotal,
      other: other,
      totalAdjusted: total < sumCats
    };
  }

  /* AI 순위(rank) vs 내 조건 실제 순위(conditionRank) 갭.
     gap = rank - conditionRank → 양수면 AI보다 내 조건에서 상승(▲), 음수면 하락(▼). */
  function applyGaps(results) {
    var order = results.slice().sort(function (a, b) { return (b.net - a.net) || (a.rank - b.rank); });
    order.forEach(function (r, i) {
      r.conditionRank = i + 1;
      r.gap = r.rank - (i + 1);
    });
  }

  /**
   * @param {object} input {total, utility, fuel, mart, convenience, overseas, mileValue, fuelPrice}
   * @param {Array} cards 카드 목록: [{slug, rank, calc_params, ...}] (rank 오름차순)
   * @returns {{input: object, results: Array, aiTopSlug: string, bestSlug: string}}
   */
  function calcCards(input, cards) {
    var s = normalizeCardInput(input);
    var results = cards.map(function (card) {
      var p = card.calc_params;
      var fn = CARD_CALC[card.slug];
      if (!fn) throw new Error('Unknown card slug: ' + card.slug);
      var r = fn(s, p);
      var annualFee = num(p.annual_fee, 0);
      var annualBenefit = r.monthly * 12;
      var net = annualBenefit - annualFee;
      return {
        slug: card.slug,
        rank: card.rank,
        annualFee: annualFee,
        monthly: r.monthly,
        annualBenefit: annualBenefit,
        net: net,
        qualified: r.qualified,
        lines: r.lines,
        diff: 0
      };
    });

    var aiTop = null, best = null;
    results.forEach(function (r) {
      if (r.rank === 1) aiTop = r;
      if (!best || r.net > best.net) best = r;
    });
    if (aiTop) {
      results.forEach(function (r) { r.diff = r.net - aiTop.net; });
    }
    results.sort(function (a, b) { return a.rank - b.rank; });
    applyGaps(results);

    return {
      input: s,
      results: results,
      aiTopSlug: aiTop ? aiTop.slug : null,
      aiTopNet: aiTop ? aiTop.net : 0,
      bestSlug: best ? best.slug : null,
      bestNet: best ? best.net : 0
    };
  }

  /* -------------------------------- 은행 -------------------------------- */

  function tierInterest(principal, tiers, days) {
    var remaining = principal;
    var interest = 0;
    for (var i = 0; i < tiers.length && remaining > 0; i++) {
      var cap = tiers[i][0];
      var rate = tiers[i][1];
      var portion = cap === null ? remaining : Math.min(remaining, cap);
      interest += floorWon(portion * (rate / 100) * days / 365);
      remaining -= portion;
    }
    return interest;
  }

  function normalizeBankInput(input) {
    var d = DEFAULTS.bank;
    var src = input || {};
    var principal = Math.max(0, num(src.principal, d.principal));
    var months = Math.min(120, Math.max(1, Math.round(num(src.months, d.months))));
    var prefer = src.prefer === undefined ? d.prefer : !!src.prefer;
    return { principal: principal, months: months, prefer: prefer, days: Math.round(months * 365 / 12) };
  }

  function calcBankOne(bank, s) {
    var spec = bank.calc_spec;
    var tiers = (s.prefer && spec.bonus_affects_calc) ? spec.best_tiers : spec.base_tiers;
    var preTax = tierInterest(s.principal, tiers, s.days);
    var tax = floorWon(preTax * TAX_RATE);
    var net = preTax - tax;
    var effRate = s.principal > 0 && s.days > 0 ? (preTax / s.principal) * (365 / s.days) * 100 : 0;
    return {
      slug: bank.slug,
      rank: bank.rank,
      tiers: tiers,
      preTax: preTax,
      tax: tax,
      net: net,
      effRate: effRate,
      bonusApplied: !!(s.prefer && spec.bonus_affects_calc)
    };
  }

  function calcBanks(input, banks) {
    var s = normalizeBankInput(input);
    var results = banks.map(function (b) { return calcBankOne(b, s); });
    var aiTop = null, best = null;
    results.forEach(function (r) {
      if (r.rank === 1) aiTop = r;
      if (!best || r.net > best.net) best = r;
    });
    if (aiTop) results.forEach(function (r) { r.diff = r.net - aiTop.net; });
    results.sort(function (a, b) { return a.rank - b.rank; });
    applyGaps(results);
    return {
      input: s,
      results: results,
      aiTopSlug: aiTop ? aiTop.slug : null,
      aiTopNet: aiTop ? aiTop.net : 0,
      bestSlug: best ? best.slug : null,
      bestNet: best ? best.net : 0
    };
  }

  /* -------------------- 통합 지갑 (카드 + 파킹통장 합산) -------------------- */

  function calcWallet(cardInput, bankInput, cards, banks) {
    var c = calcCards(cardInput, cards);
    var b = calcBanks(bankInput, banks);
    var aiTotal = c.aiTopNet + b.aiTopNet;
    var bestTotal = c.bestNet + b.bestNet;
    return {
      card: c,
      bank: b,
      aiTotal: aiTotal,
      bestTotal: bestTotal,
      diff: bestTotal - aiTotal,
      cardDiff: c.bestNet - c.aiTopNet,
      bankDiff: b.bestNet - b.aiTopNet
    };
  }

  /* -------------------- 주소(쿼리스트링) 저장·복원 -------------------- */

  function parseQuery(search, fields) {
    var out = {};
    var invalid = [];
    var any = false;
    var params;
    try {
      params = new URLSearchParams(search || '');
    } catch (e) {
      return { input: out, invalid: invalid, hasState: false };
    }
    Object.keys(fields).forEach(function (k) {
      if (!params.has(k)) return;
      any = true;
      var raw = String(params.get(k)).replace(/[^0-9.\-]/g, '');
      var n = parseFloat(raw);
      if (!isFinite(n)) { invalid.push(k); return; }
      var lo = fields[k][0], hi = fields[k][1];
      if (n < lo || n > hi) { invalid.push(k); n = Math.min(hi, Math.max(lo, n)); }
      out[k] = n;
    });
    return { input: out, invalid: invalid, hasState: any };
  }

  function parseCardQuery(search) { return parseQuery(search, CARD_QUERY_FIELDS); }

  function parseBankQuery(search) {
    var r = parseQuery(search, BANK_QUERY_FIELDS);
    var params;
    try { params = new URLSearchParams(search || ''); } catch (e) { return r; }
    if (params.has('prefer')) {
      r.hasState = true;
      var pv = params.get('prefer');
      if (pv === '1' || pv === 'true') r.input.prefer = true;
      else if (pv === '0' || pv === 'false') r.input.prefer = false;
      else r.invalid.push('prefer');
    }
    return r;
  }

  function buildCardQuery(input) {
    var s = normalizeCardInput(input);
    return 'total=' + Math.round(s.total) + '&utility=' + Math.round(s.utility) +
      '&fuel=' + Math.round(s.fuel) + '&mart=' + Math.round(s.mart) +
      '&convenience=' + Math.round(s.convenience) + '&overseas=' + Math.round(s.overseas) +
      '&mileValue=' + Math.round(s.mileValue) + '&fuelPrice=' + Math.round(s.fuelPrice);
  }

  function buildBankQuery(input) {
    var s = normalizeBankInput(input);
    return 'principal=' + Math.round(s.principal) + '&months=' + Math.round(s.months) +
      '&prefer=' + (s.prefer ? '1' : '0');
  }

  function findScenario(id) {
    for (var i = 0; i < SCENARIOS.length; i++) if (SCENARIOS[i].id === id) return SCENARIOS[i];
    return null;
  }

  return {
    TAX_RATE: TAX_RATE,
    DEFAULTS: DEFAULTS,
    SCENARIOS: SCENARIOS,
    normalizeCardInput: normalizeCardInput,
    normalizeBankInput: normalizeBankInput,
    calcCards: calcCards,
    calcBanks: calcBanks,
    calcWallet: calcWallet,
    parseCardQuery: parseCardQuery,
    parseBankQuery: parseBankQuery,
    buildCardQuery: buildCardQuery,
    buildBankQuery: buildBankQuery,
    findScenario: findScenario,
    tierInterest: tierInterest
  };
});
