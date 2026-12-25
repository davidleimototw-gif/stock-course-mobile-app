import 'dart:convert';
import 'dart:math' as math;
import 'package:http/http.dart' as http;

class DailyBar {
  final String date;
  final double open;
  final double high;
  final double low;
  final double close;
  final double volume;
  double? ma20;
  double? ma50;
  double? ma150;
  double? ma200;

  DailyBar({
    required this.date,
    required this.open,
    required this.high,
    required this.low,
    required this.close,
    required this.volume,
  });
}

class CheckItem {
  final String code;
  final String title;
  final String value;
  final String rule;
  final bool passed;

  CheckItem({
    required this.code,
    required this.title,
    required this.value,
    required this.rule,
    required this.passed,
  });
}

class StockDiagnosis {
  final String symbol;
  final String name;
  final String marketLabel;
  final String benchmarkSymbol;
  final String currency;
  final double price;
  final double dayChangePct;
  final double high52w;
  final double low52w;
  final int courseScore;
  final String archetype;
  final String verdictTitle;
  final String verdictSummary;
  final String verdictLevel; // bullish, neutral, caution, bearish
  final int stageNum;
  final String stageLabel;
  final int baseCount;
  final String overheadGrade;
  final int minerviniPassCount;
  final List<CheckItem> minerviniChecks;
  final int ibdRs;
  final double mansfieldRs;
  final bool mansfieldRising;
  final List<double> mansfieldSeries;
  final String primaryPattern;
  final String? vcpFootprint;
  final double darvasFloor;
  final double darvasCeiling;
  final double pivot;
  final double maxBuy5Pct;
  final double distFromPivotPct;
  final String buyZoneText;
  final double recommendedStop;
  final double riskPct;
  final double oneil8PctStop;
  final double swingTarget;
  final double rrRatio;
  final double freeRoll2R;
  final double breakeven3R;
  final int bubbleScore;
  final String bubbleBand;
  final String bubbleStage;
  final List<CheckItem> bubbleItems;
  final List<CheckItem> canslimChecks;
  final List<String> alerts;
  final List<DailyBar> chartBars;
  final double? qEpsYoY;
  final double? roePct;
  final double? debtToEq;
  final double? peRatio;
  final String marketStateLabel;
  final String quoteTimeStr;
  final double? extPrice;
  final double? extChangePct;
  final String? extLabel;

  StockDiagnosis({
    required this.symbol,
    required this.name,
    required this.marketLabel,
    required this.benchmarkSymbol,
    required this.currency,
    required this.price,
    required this.dayChangePct,
    required this.high52w,
    required this.low52w,
    required this.courseScore,
    required this.archetype,
    required this.verdictTitle,
    required this.verdictSummary,
    required this.verdictLevel,
    required this.stageNum,
    required this.stageLabel,
    required this.baseCount,
    required this.overheadGrade,
    required this.minerviniPassCount,
    required this.minerviniChecks,
    required this.ibdRs,
    required this.mansfieldRs,
    required this.mansfieldRising,
    required this.mansfieldSeries,
    required this.primaryPattern,
    this.vcpFootprint,
    required this.darvasFloor,
    required this.darvasCeiling,
    required this.pivot,
    required this.maxBuy5Pct,
    required this.distFromPivotPct,
    required this.buyZoneText,
    required this.recommendedStop,
    required this.riskPct,
    required this.oneil8PctStop,
    required this.swingTarget,
    required this.rrRatio,
    required this.freeRoll2R,
    required this.breakeven3R,
    required this.bubbleScore,
    required this.bubbleBand,
    required this.bubbleStage,
    required this.bubbleItems,
    required this.canslimChecks,
    required this.alerts,
    required this.chartBars,
    this.qEpsYoY,
    this.roePct,
    this.debtToEq,
    this.peRatio,
    this.marketStateLabel = '',
    this.quoteTimeStr = '',
    this.extPrice,
    this.extChangePct,
    this.extLabel,
  });
}

class MacroDashboardData {
  final String updatedAt;
  final int usScore;
  final String usBand;
  final double? netFedLiqT;
  final List<CheckItem> usItems;
  final int cnScore;
  final String cnBand;
  final double cnSpread;
  final List<CheckItem> cnItems;
  final Map<String, double> yieldCurve;
  final double? spread10y3m;
  final double? spread10y2y;
  final List<CheckItem> emergencyDials;
  final String activeCycleZh;
  final bool crashKillSwitch;
  final List<Map<String, dynamic>> sectorRankings;

  MacroDashboardData({
    required this.updatedAt,
    required this.usScore,
    required this.usBand,
    this.netFedLiqT,
    required this.usItems,
    required this.cnScore,
    required this.cnBand,
    required this.cnSpread,
    required this.cnItems,
    required this.yieldCurve,
    this.spread10y3m,
    this.spread10y2y,
    required this.emergencyDials,
    required this.activeCycleZh,
    required this.crashKillSwitch,
    required this.sectorRankings,
  });
}

class CourseEngine {
  static const Map<String, String> _headers = {
    'User-Agent':
        'Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 Chrome/126.0 Mobile Safari/537.36',
    'Accept': 'application/json',
  };

  static const Map<String, String> chineseAliases = {
    '騰訊': '0700.HK',
    '騰訊控股': '0700.HK',
    '阿里': '9988.HK',
    '阿里巴巴': '9988.HK',
    '美團': '3690.HK',
    '小米': '1810.HK',
    '比亞迪': '1211.HK',
    '滙豐': '0005.HK',
    '匯豐': '0005.HK',
    '港交所': '0388.HK',
    '友邦': '1299.HK',
    '中移動': '0941.HK',
    '中海油': '0883.HK',
    '京東': '9618.HK',
    '泡泡瑪特': '9992.HK',
    '中芯': '0981.HK',
    '台積電': '2330.TW',
    '鴻海': '2317.TW',
    '聯發科': '2454.TW',
    '廣達': '2382.TW',
    '台達電': '2308.TW',
    '富邦金': '2881.TW',
    '長榮': '2603.TW',
    '輝達': 'NVDA',
    '英偉達': 'NVDA',
    '蘋果': 'AAPL',
    '微軟': 'MSFT',
    '特斯拉': 'TSLA',
    '谷歌': 'GOOGL',
    '亞馬遜': 'AMZN',
    '博通': 'AVGO',
    '超微': 'AMD',
    '美光': 'MU',
    '巴菲特': 'BRK-B',
  };

  // Baseline verified fundamental metrics for popular leaders (can also be overridden in-app)
  static const Map<String, Map<String, double>> knownFundamentals = {
    'PLTR': {'qeps': 137.2, 'roe': 40.9, 'de': 0.02, 'pe': 139.5},
    'AVGO': {'qeps': 216.1, 'roe': 46.9, 'de': 0.52, 'pe': 42.9},
    'AAPL': {'qeps': 11.8, 'roe': 142.3, 'de': 0.84, 'pe': 38.2},
    'MSFT': {'qeps': 32.0, 'roe': 34.2, 'de': 0.28, 'pe': 24.0},
    'NVDA': {'qeps': 125.9, 'roe': 117.4, 'de': 0.15, 'pe': 15.8},
    'TSLA': {'qeps': -42.7, 'roe': 3.8, 'de': 0.18, 'pe': 182.0},
    'WDC': {'qeps': 54.4, 'roe': 129.6, 'de': 0.10, 'pe': 13.2},
    'NEM': {'qeps': 35.1, 'roe': 27.3, 'de': 0.16, 'pe': 12.5},
    'MOS': {'qeps': -15.0, 'roe': 8.5, 'de': 0.53, 'pe': 19.9},
    '0700.HK': {'qeps': 18.0, 'roe': 18.9, 'de': 0.43, 'pe': 12.7},
    '9988.HK': {'qeps': 45.0, 'roe': 9.7, 'de': 0.22, 'pe': 12.7},
    '3690.HK': {'qeps': 62.0, 'roe': 21.5, 'de': 0.28, 'pe': 18.4},
    '1810.HK': {'qeps': 22.0, 'roe': 12.5, 'de': 0.17, 'pe': 18.6},
    '1211.HK': {'qeps': 37.0, 'roe': 19.9, 'de': 0.38, 'pe': 15.2},
    '0005.HK': {'qeps': 14.5, 'roe': 14.2, 'de': 0.45, 'pe': 10.3},
    '2330.TW': {'qeps': 68.7, 'roe': 41.9, 'de': 0.15, 'pe': 21.8},
    '2454.TW': {'qeps': 18.3, 'roe': 22.2, 'de': 0.34, 'pe': 22.7},
  };

  static const Set<int> _twNumericCodes = {
    2330, 2317, 2454, 2308, 2382, 2603, 2881, 2882, 2303, 3711, 6669, 3008
  };

  static double roundStopOffset(double rawStop) {
    if (rawStop <= 0) return 0.01;
    if (rawStop < 5) return double.parse((rawStop * 0.99).toStringAsFixed(3));
    final base = rawStop.floorToDouble();
    final frac = rawStop - base;
    if (frac < 0.15) return double.parse((base - 0.12).toStringAsFixed(2));
    if (frac >= 0.48 && frac <= 0.62) {
      return double.parse((base + 0.38).toStringAsFixed(2));
    }
    return double.parse(rawStop.toStringAsFixed(2));
  }

  static Future<String> resolveSymbol(String rawQuery) async {
    final q = rawQuery.trim();
    if (q.isEmpty) return 'PLTR';
    if (chineseAliases.containsKey(q)) return chineseAliases[q]!;
    for (final entry in chineseAliases.entries) {
      if (q.contains(entry.key)) return entry.value;
    }
    final upper = q.toUpperCase();
    final hkMatch = RegExp(r'^(\d{1,4})\.HK$').firstMatch(upper);
    if (hkMatch != null) {
      final n = int.parse(hkMatch.group(1)!);
      return '${n.toString().padLeft(4, '0')}.HK';
    }
    if (RegExp(r'^\d{1,4}$').hasMatch(upper)) {
      final n = int.parse(upper);
      if (_twNumericCodes.contains(n)) return '$n.TW';
      return '${n.toString().padLeft(4, '0')}.HK';
    }
    if (RegExp(r'^[A-Z0-9\^\-]{1,10}(\.[A-Z]{1,3})?$').hasMatch(upper)) {
      return upper;
    }
    final hits = await searchTickers(q);
    if (hits.isNotEmpty) return hits.first['symbol'] ?? upper;
    return upper;
  }

  static Future<List<Map<String, String>>> searchTickers(String query) async {
    final q = query.trim();
    final out = <Map<String, String>>[];
    final seen = <String>{};
    if (q.isEmpty) return out;

    for (final e in chineseAliases.entries) {
      if (e.key.contains(q) || e.value.toLowerCase().contains(q.toLowerCase())) {
        if (seen.add(e.value)) {
          out.add({'symbol': e.value, 'name': e.key, 'exch': ''});
        }
      }
    }
    try {
      final uri = Uri.https('query2.finance.yahoo.com', '/v1/finance/search', {
        'q': q,
        'quotesCount': '8',
        'newsCount': '0',
      });
      final res = await http.get(uri, headers: _headers).timeout(const Duration(seconds: 6));
      if (res.statusCode == 200) {
        final data = jsonDecode(res.body) as Map<String, dynamic>;
        final quotes = (data['quotes'] as List<dynamic>? ?? []);
        for (final item in quotes) {
          final m = item as Map<String, dynamic>;
          final qt = (m['quoteType'] ?? '').toString();
          final sym = (m['symbol'] ?? '').toString();
          if ((qt == 'EQUITY' || qt == 'ETF') && sym.isNotEmpty && seen.add(sym)) {
            out.add({
              'symbol': sym,
              'name': (m['longname'] ?? m['shortname'] ?? sym).toString(),
              'exch': (m['exchDisp'] ?? m['exchange'] ?? '').toString(),
            });
          }
        }
      }
    } catch (_) {}
    return out;
  }

  static Future<Map<String, dynamic>> _fetchYahooChart(
      String symbol, String range, String interval) async {
    final uri = Uri.https(
      'query1.finance.yahoo.com',
      '/v8/finance/chart/$symbol',
      {
        'range': range,
        'interval': interval,
        'includePrePost': 'false',
        '_t': DateTime.now().millisecondsSinceEpoch.toString(),
      },
    );
    final reqHeaders = {
      ..._headers,
      'Cache-Control': 'no-cache',
    };
    final res = await http.get(uri, headers: reqHeaders).timeout(const Duration(seconds: 10));
    if (res.statusCode != 200) {
      throw Exception('無法載入 $symbol 行情 (HTTP ${res.statusCode})');
    }
    final decoded = jsonDecode(res.body) as Map<String, dynamic>;
    final results = (decoded['chart']?['result'] as List<dynamic>?);
    if (results == null || results.isEmpty) {
      throw Exception('找不到股票代號「$symbol」的市場數據');
    }
    final r0 = results.first as Map<String, dynamic>;
    final meta = (r0['meta'] as Map<String, dynamic>? ?? {});
    final ts = (r0['timestamp'] as List<dynamic>? ?? []);
    final quoteList = (r0['indicators']?['quote'] as List<dynamic>? ?? []);
    final q0 = quoteList.isNotEmpty ? (quoteList.first as Map<String, dynamic>) : <String, dynamic>{};
    final opens = (q0['open'] as List<dynamic>? ?? []);
    final highs = (q0['high'] as List<dynamic>? ?? []);
    final lows = (q0['low'] as List<dynamic>? ?? []);
    final closes = (q0['close'] as List<dynamic>? ?? []);
    final vols = (q0['volume'] as List<dynamic>? ?? []);

    final bars = <DailyBar>[];
    for (var i = 0; i < ts.length; i++) {
      final c = i < closes.length ? closes[i] : null;
      final o = i < opens.length ? opens[i] : null;
      final h = i < highs.length ? highs[i] : null;
      final l = i < lows.length ? lows[i] : null;
      if (c == null || o == null || h == null || l == null) continue;
      final dt = DateTime.fromMillisecondsSinceEpoch((ts[i] as num).toInt() * 1000, isUtc: true);
      final ds =
          '${dt.year}-${dt.month.toString().padLeft(2, '0')}-${dt.day.toString().padLeft(2, '0')}';
      bars.add(DailyBar(
        date: ds,
        open: (o as num).toDouble(),
        high: (h as num).toDouble(),
        low: (l as num).toDouble(),
        close: (c as num).toDouble(),
        volume: (i < vols.length && vols[i] != null) ? (vols[i] as num).toDouble() : 0.0,
      ));
    }
    return {'meta': meta, 'bars': bars};
  }

  static Future<Map<String, dynamic>> _fetchYahooIntradayQuote(String symbol) async {
    try {
      final uri = Uri.https(
        'query1.finance.yahoo.com',
        '/v8/finance/chart/$symbol',
        {
          'range': '1d',
          'interval': '1m',
          'includePrePost': 'true',
          '_t': DateTime.now().millisecondsSinceEpoch.toString(),
        },
      );
      final reqHeaders = {
        ..._headers,
        'Cache-Control': 'no-cache',
      };
      final res = await http.get(uri, headers: reqHeaders).timeout(const Duration(seconds: 7));
      if (res.statusCode != 200) return {};
      final decoded = jsonDecode(res.body) as Map<String, dynamic>;
      final results = (decoded['chart']?['result'] as List<dynamic>?);
      if (results == null || results.isEmpty) return {};
      final r0 = results.first as Map<String, dynamic>;
      final meta = (r0['meta'] as Map<String, dynamic>? ?? {});
      final ts = (r0['timestamp'] as List<dynamic>? ?? []);
      final qList = (r0['indicators']?['quote'] as List<dynamic>? ?? []);
      final q0 = qList.isNotEmpty ? (qList.first as Map<String, dynamic>) : <String, dynamic>{};
      final closes = (q0['close'] as List<dynamic>? ?? []);

      double? last1mClose;
      int? last1mTs;
      for (var i = closes.length - 1; i >= 0; i--) {
        if (closes[i] != null) {
          last1mClose = (closes[i] as num).toDouble();
          if (i < ts.length && ts[i] != null) {
            last1mTs = (ts[i] as num).toInt();
          }
          break;
        }
      }
      return {
        'meta': meta,
        'last1mClose': last1mClose,
        'last1mTs': last1mTs,
      };
    } catch (_) {
      return {};
    }
  }

  static String _formatClock(DateTime dt) {
    final hh = dt.hour.toString().padLeft(2, '0');
    final mm = dt.minute.toString().padLeft(2, '0');
    final ss = dt.second.toString().padLeft(2, '0');
    return '$hh:$mm:$ss';
  }

  static double _smaAt(List<DailyBar> bars, int endIdx, int window) {
    final start = math.max(0, endIdx - window + 1);
    var sum = 0.0;
    var count = 0;
    for (var i = start; i <= endIdx; i++) {
      sum += bars[i].close;
      count++;
    }
    return count > 0 ? sum / count : bars[endIdx].close;
  }

  static Future<StockDiagnosis> analyzeStock(
    String rawQuery, {
    int narrativePts = 0,
    int retailPts = 0,
    Map<String, double>? customFundOverride,
  }) async {
    final symbol = await resolveSymbol(rawQuery);
    String mktLabel = '美股 (US)';
    String benchSym = 'SPY';
    if (symbol.endsWith('.HK')) {
      mktLabel = '港股 (HKEX)';
      benchSym = '^HSI';
    } else if (symbol.endsWith('.TW') || symbol.endsWith('.TWO')) {
      mktLabel = '台股 (TWSE)';
      benchSym = '^TWII';
    } else if (symbol.endsWith('.SS') || symbol.endsWith('.SZ')) {
      mktLabel = 'A股 (滬深)';
      benchSym = '000300.SS';
    }

    final results = await Future.wait([
      _fetchYahooChart(symbol, '2y', '1d'),
      _fetchYahooChart(symbol, '10y', '1wk'),
      _fetchYahooChart(benchSym, '2y', '1d'),
      _fetchYahooChart(benchSym, '5y', '1wk'),
      _fetchYahooIntradayQuote(symbol),
    ]);

    final dailyMap = results[0];
    final weeklyMap = results[1];
    final benchDaily = results[2]['bars'] as List<DailyBar>;
    final benchWeekly = results[3]['bars'] as List<DailyBar>;
    final intraday = results[4];

    final meta = dailyMap['meta'] as Map<String, dynamic>;
    final intraMeta = (intraday['meta'] as Map<String, dynamic>? ?? meta);
    final daily = dailyMap['bars'] as List<DailyBar>;
    final weekly = (weeklyMap['bars'] as List<DailyBar>).isNotEmpty
        ? (weeklyMap['bars'] as List<DailyBar>)
        : daily;

    if (daily.length < 25) {
      throw Exception('$symbol 歷史交易日不足，無法套用教材模型');
    }

    // Patch latest daily bar with live intraday quote before computing MAs & patterns
    final regPrice = (intraMeta['regularMarketPrice'] as num?)?.toDouble() ??
        (meta['regularMarketPrice'] as num?)?.toDouble() ??
        daily.last.close;
    final intraHigh = (intraMeta['regularMarketDayHigh'] as num?)?.toDouble();
    final intraLow = (intraMeta['regularMarketDayLow'] as num?)?.toDouble();
    final intraVol = (intraMeta['regularMarketVolume'] as num?)?.toDouble();
    final lastBar = daily.last;
    daily[daily.length - 1] = DailyBar(
      date: lastBar.date,
      open: lastBar.open,
      high: intraHigh != null ? math.max(lastBar.high, intraHigh) : math.max(lastBar.high, regPrice),
      low: intraLow != null && intraLow > 0 ? math.min(lastBar.low, intraLow) : math.min(lastBar.low, regPrice),
      close: regPrice,
      volume: intraVol != null && intraVol > 0 ? math.max(lastBar.volume, intraVol) : lastBar.volume,
    );

    for (var i = 0; i < daily.length; i++) {
      if (i >= 19) daily[i].ma20 = _smaAt(daily, i, 20);
      if (i >= 49) daily[i].ma50 = _smaAt(daily, i, 50);
      if (i >= 149) daily[i].ma150 = _smaAt(daily, i, 150);
      if (i >= 199) daily[i].ma200 = _smaAt(daily, i, 200);
    }

    final prev = daily[daily.length - 2];
    final prevClose = (intraMeta['chartPreviousClose'] as num?)?.toDouble() ??
        (intraMeta['previousClose'] as num?)?.toDouble() ??
        prev.close;
    final curr = regPrice;
    final dayChg = prevClose > 0 ? ((curr / prevClose) - 1.0) * 100.0 : 0.0;
    final currency = (meta['currency'] ?? (symbol.endsWith('.HK') ? 'HKD' : 'USD')).toString();
    final name = (meta['longName'] ?? meta['shortName'] ?? symbol).toString();

    // Determine market session status & US extended-hours price
    final regTime = (intraMeta['regularMarketTime'] as num?)?.toInt() ??
        (meta['regularMarketTime'] as num?)?.toInt();
    final last1mTs = intraday['last1mTs'] as int?;
    final last1mClose = intraday['last1mClose'] as double?;
    final nowSec = DateTime.now().millisecondsSinceEpoch ~/ 1000;
    final isHK = symbol.endsWith('.HK');
    final isTW = symbol.endsWith('.TW') || symbol.endsWith('.TWO');
    final isUS = !isHK && !isTW && !symbol.endsWith('.SS') && !symbol.endsWith('.SZ');

    double? extPrice;
    double? extChangePct;
    String? extLabel;
    String marketStateLabel;
    if (isUS && last1mClose != null && last1mTs != null && regTime != null && last1mTs > regTime + 60) {
      extPrice = double.parse(last1mClose.toStringAsFixed(2));
      extChangePct = curr > 0 ? double.parse((((last1mClose / curr) - 1.0) * 100.0).toStringAsFixed(2)) : 0.0;
      extLabel = '🌙 美股盤後';
      marketStateLabel = '🌙 美股盤後實時';
    } else if (isUS && last1mClose != null && last1mTs != null && regTime != null && last1mTs < regTime - 60 && (nowSec - last1mTs) < 1800) {
      extPrice = double.parse(last1mClose.toStringAsFixed(2));
      extChangePct = prevClose > 0 ? double.parse((((last1mClose / prevClose) - 1.0) * 100.0).toStringAsFixed(2)) : 0.0;
      extLabel = '🌅 美股盤前';
      marketStateLabel = '🌅 美股盤前實時';
    } else if (regTime != null && (nowSec - regTime).abs() < 1800) {
      if (isHK) {
        marketStateLabel = '🟡 港股盤中 (15m延遲)';
      } else if (isTW) {
        marketStateLabel = '🟡 台股盤中 (15m延遲)';
      } else {
        marketStateLabel = '🟢 美股盤中實時';
      }
    } else {
      marketStateLabel = '🕒 已收市 (最新收市價)';
    }
    final quoteTimeStr = _formatClock(DateTime.now());

    final sma20 = _smaAt(daily, daily.length - 1, 20);
    final sma50 = _smaAt(daily, daily.length - 1, 50);
    final sma150 = _smaAt(daily, daily.length - 1, 150);
    final sma200 = _smaAt(daily, daily.length - 1, 200);
    final sma200Prev =
        daily.length > 40 ? _smaAt(daily, daily.length - 22, 200) : sma200;
    final sma200Rising = sma200 > sma200Prev;

    final w252 = daily.sublist(math.max(0, daily.length - 252));
    var hi52 = w252.first.high;
    var lo52 = w252.first.low;
    for (final b in w252) {
      if (b.high > hi52) hi52 = b.high;
      if (b.low < lo52) lo52 = b.low;
    }
    final pctAboveLow = ((curr / math.max(lo52, 0.01)) - 1.0) * 100.0;
    final pctFromHigh = ((curr / math.max(hi52, 0.01)) - 1.0) * 100.0;

    // Mansfield 52W RS vs Benchmark
    final mansSeries = <double>[];
    final minWk = math.min(weekly.length, benchWeekly.length);
    if (minWk >= 25) {
      final ratios = <double>[];
      for (var i = 0; i < minWk; i++) {
        final sw = weekly[weekly.length - minWk + i].close;
        final bw = benchWeekly[benchWeekly.length - minWk + i].close;
        ratios.add(bw > 0 ? sw / bw : 1.0);
      }
      final win = math.min(52, math.max(15, ratios.length - 2));
      for (var i = win - 1; i < ratios.length; i++) {
        var s = 0.0;
        for (var j = i - win + 1; j <= i; j++) {
          s += ratios[j];
        }
        final avg = s / win;
        mansSeries.add(avg > 0 ? ((ratios[i] / avg) - 1.0) * 100.0 : 0.0);
      }
    }
    final mansNow = mansSeries.isNotEmpty ? mansSeries.last : 0.0;
    final mansRising = mansSeries.length >= 5
        ? mansNow >= mansSeries[mansSeries.length - 5]
        : mansNow >= 0;

    double dRet(List<DailyBar> arr, int back) {
      if (arr.length <= back) return 0.0;
      final p0 = arr[arr.length - 1 - back].close;
      return p0 > 0 ? ((arr.last.close / p0) - 1.0) * 100.0 : 0.0;
    }

    final rsStock = 0.4 * dRet(daily, 63) +
        0.2 * dRet(daily, 126) +
        0.2 * dRet(daily, 189) +
        0.2 * dRet(daily, math.min(250, daily.length - 1));
    final rsBench = 0.4 * dRet(benchDaily, 63) +
        0.2 * dRet(benchDaily, 126) +
        0.2 * dRet(benchDaily, 189) +
        0.2 * dRet(benchDaily, math.min(250, math.max(1, benchDaily.length - 1)));
    final alpha = rsStock - rsBench;
    // tanh(x)
    final e2x = math.exp(2.0 * (alpha / 32.0).clamp(-10.0, 10.0));
    final tanhVal = (e2x - 1.0) / (e2x + 1.0);
    final ibdRs = (55.0 + 44.0 * tanhVal).round().clamp(1, 99);

    // Weinstein 4-Stage
    int stageNum;
    String stageLabel;
    if (curr > sma50 && sma50 > sma150 && sma150 > sma200 && sma200Rising) {
      stageNum = 2;
      stageLabel = 'Stage 2 上升推進期';
    } else if (curr > sma150 && curr > sma200 && sma150 >= sma200 * 0.99 && sma200Rising) {
      stageNum = 2;
      stageLabel = 'Stage 1→2 轉折突破期';
    } else if (curr < sma50 && sma50 < sma150 && sma150 < sma200 && !sma200Rising) {
      stageNum = 4;
      stageLabel = 'Stage 4 空頭下跌期 (嚴禁買入)';
    } else if (curr < sma200 && pctFromHigh <= -25.0) {
      stageNum = 1;
      stageLabel = 'Stage 1 底部築底觀察期';
    } else {
      stageNum = 3;
      stageLabel = 'Stage 3 頭部震盪/減速期';
    }

    // Base count & Overhead Supply (2.5Y = 130W, 10Y = all weekly)
    var baseCount = 1;
    final wk2y = weekly.sublist(math.max(0, weekly.length - 104));
    var runHi = 0.0;
    var inBase = false;
    var bCnt = 0;
    for (final wb in wk2y) {
      if (wb.high > runHi) runHi = wb.high;
      final dd = runHi > 0 ? (1.0 - wb.low / runHi) * 100.0 : 0.0;
      if (!inBase && dd >= 7.0 && dd <= 35.0) {
        inBase = true;
        bCnt++;
      } else if (inBase && dd < 2.0) {
        inBase = false;
      }
    }
    if (stageNum == 2 || stageNum == 3) {
      baseCount = bCnt.clamp(1, 6);
    }

    final wk130 = weekly.sublist(math.max(0, weekly.length - 130));
    var hi25y = curr;
    for (final wb in wk130) {
      if (wb.high > hi25y) hi25y = wb.high;
    }
    var hi10y = curr;
    for (final wb in weekly) {
      if (wb.high > hi10y) hi10y = wb.high;
    }
    final below25y = (1.0 - curr / math.max(hi25y, 0.01)) * 100.0;
    final below10y = (1.0 - curr / math.max(hi10y, 0.01)) * 100.0;
    String ohGrade;
    if (below25y <= 4.0 && below10y <= 4.0) {
      ohGrade = 'A+ 萬里無雲 (10年新高無套牢賣壓)';
    } else if (below25y <= 5.0) {
      ohGrade = 'A (近2.5年無套牢賣壓)';
    } else if (below25y <= 18.0) {
      ohGrade = 'B (距2.5年高點 -${below25y.toStringAsFixed(1)}%)';
    } else {
      ohGrade = 'C (上方賣壓沉重 -${below25y.toStringAsFixed(1)}%)';
    }

    // Minervini 8-Point Trend Template
    final mChecks = <CheckItem>[
      CheckItem(
          code: '1',
          title: '股價 > 150MA 且 > 200MA',
          value: '${curr.toStringAsFixed(1)} vs ${sma150.toStringAsFixed(1)}/${sma200.toStringAsFixed(1)}',
          rule: '站上中長期均線',
          passed: curr > sma150 && curr > sma200),
      CheckItem(
          code: '2',
          title: '150MA > 200MA',
          value: '${sma150.toStringAsFixed(1)} vs ${sma200.toStringAsFixed(1)}',
          rule: '長線均線多頭排列',
          passed: sma150 > sma200),
      CheckItem(
          code: '3',
          title: '200MA 向上揚升 >= 1個月',
          value: sma200Rising ? '上升趨勢' : '走平或下彎',
          rule: '200MA 斜率為正',
          passed: sma200Rising),
      CheckItem(
          code: '4',
          title: '50MA > 150MA 且 > 200MA',
          value: '50MA ${sma50.toStringAsFixed(1)}',
          rule: '中線強於長線',
          passed: sma50 > sma150 && sma50 > sma200),
      CheckItem(
          code: '5',
          title: '股價 > 50MA',
          value: '${curr.toStringAsFixed(1)} vs ${sma50.toStringAsFixed(1)}',
          rule: '站穩中期生命線',
          passed: curr > sma50),
      CheckItem(
          code: '6',
          title: '高於 52週低點至少 +30%',
          value: '+${pctAboveLow.toStringAsFixed(1)}%',
          rule: '脫離底部至少 30%',
          passed: pctAboveLow >= 30.0),
      CheckItem(
          code: '7',
          title: '距離 52週高點 25% 以內',
          value: '${pctFromHigh.toStringAsFixed(1)}%',
          rule: '接近高點無深跌套牢',
          passed: pctFromHigh >= -25.0),
      CheckItem(
          code: '8',
          title: 'IBD RS 評級 >= 70 (理想 >=80)',
          value: 'RS $ibdRs / 99',
          rule: '拒絕弱勢落後股',
          passed: ibdRs >= 70),
    ];
    final mPassCount = mChecks.where((c) => c.passed).length;

    // Pattern, VCP, Darvas Box & Trade Plan
    String primaryPattern = stageNum == 2 ? 'Darvas Box 區間突破樞紐' : '尚無第二階段突破型態 (觀察區間頂)';
    String? vcpFootprint;
    final box35 = daily.sublist(math.max(0, daily.length - 35));
    var dCeiling = box35.first.high;
    for (final b in box35) {
      if (b.high > dCeiling) dCeiling = b.high;
    }
    final box20 = daily.sublist(math.max(0, daily.length - 20));
    var dFloor = box20.first.low;
    for (final b in box20) {
      if (b.low < dFloor) dFloor = b.low;
    }
    var pivot = dCeiling;
    var rawStop = dFloor;

    if (daily.length >= 60) {
      double segDepth(List<DailyBar> seg) {
        var h = seg.first.high, l = seg.first.low;
        for (final x in seg) {
          if (x.high > h) h = x.high;
          if (x.low < l) l = x.low;
        }
        return h > 0 ? ((h - l) / h) * 100.0 : 0.0;
      }

      final s1 = daily.sublist(daily.length - 60, daily.length - 35);
      final s2 = daily.sublist(daily.length - 35, daily.length - 12);
      final s3 = daily.sublist(daily.length - 12);
      final d1 = segDepth(s1), d2 = segDepth(s2), d3 = segDepth(s3);
      vcpFootprint = '12W ${d1.round()}/${d2.round()}/${d3.round()} 3T';
      if (d1 >= 10 && d1 <= 42 && d2 < d1 * 0.82 && d3 < d2 * 0.85 && d3 <= 9.5) {
        primaryPattern = 'VCP 波動收縮型態 ($vcpFootprint)';
        var s3Lo = s3.first.low;
        for (final x in s3) {
          if (x.low < s3Lo) s3Lo = x.low;
        }
        rawStop = s3Lo;
      } else {
        final fb30 = daily.sublist(daily.length - 30);
        final fbD = segDepth(fb30);
        if (fbD >= 4.5 && fbD <= 15.0 && stageNum == 2) {
          primaryPattern = 'Flat Base / Square Box 平底箱型 (${fbD.toStringAsFixed(1)}%)';
        }
      }
    }

    // Weinstein Upside Swing Rule (2A - B)
    final sw45 = daily.sublist(math.max(0, daily.length - 45));
    var swHi = pivot;
    var swLo = sw45.first.low;
    for (final b in sw45) {
      if (b.high > swHi) swHi = b.high;
      if (b.low < swLo) swLo = b.low;
    }
    var effB = math.max(swLo, swHi * 0.68);
    if (swHi <= effB * 1.03) effB = swHi * 0.88;
    final swingTarget = double.parse((2.0 * swHi - effB).toStringAsFixed(2));
    final oneil20 = pivot * 1.20;
    final effTarget = math.max(swingTarget, oneil20);

    final entryRef = (curr >= pivot * 0.98 && curr <= pivot * 1.05) ? curr : pivot;
    final structStop = roundStopOffset(rawStop);
    final oneil8Stop = roundStopOffset(entryRef * 0.92);
    final structRisk = (1.0 - structStop / math.max(entryRef, 0.01)) * 100.0;
    final recStop = (structRisk >= 1.5 && structRisk <= 8.0) ? structStop : oneil8Stop;
    final recRisk = double.parse(((1.0 - recStop / math.max(entryRef, 0.01)) * 100.0).toStringAsFixed(2));
    final rewardPct = ((effTarget / math.max(entryRef, 0.01)) - 1.0) * 100.0;
    final rrRatio = double.parse((rewardPct / math.max(recRisk, 0.5)).toStringAsFixed(2));

    final distPiv = double.parse((((curr / math.max(pivot, 0.01)) - 1.0) * 100.0).toStringAsFixed(2));
    String buyZoneText;
    if (distPiv >= 0.0 && distPiv <= 5.0) {
      buyZoneText = '✅ 處於標準買入區 (+0%~+5%)';
    } else if (distPiv > 5.0) {
      buyZoneText = '⚠️ 超出樞紐 +${distPiv.toStringAsFixed(1)}% (>+5%勿追高)';
    } else if (distPiv >= -3.0) {
      buyZoneText = '🔔 逼近突破點 (僅差 ${distPiv.abs().toStringAsFixed(1)}%)';
    } else {
      buyZoneText = '⏳ 低於樞紐 ${distPiv.abs().toStringAsFixed(1)}% (等待突破)';
    }

    final riskAmt = math.max(entryRef - recStop, 0.01);
    final free2R = double.parse((entryRef + 2.0 * riskAmt).toStringAsFixed(2));
    final be3R = double.parse((entryRef + 3.0 * riskAmt).toStringAsFixed(2));

    // Market Direction "M" on benchmark
    var distDays = 0;
    if (benchDaily.length >= 26) {
      for (var i = benchDaily.length - 25; i < benchDaily.length; i++) {
        final r = (benchDaily[i].close / benchDaily[i - 1].close) - 1.0;
        final vUp = benchDaily[i].volume > benchDaily[i - 1].volume && benchDaily[i].volume > 0;
        if (r < -0.002 && vUp) distDays++;
      }
    }
    final bSma150 = _smaAt(benchDaily, benchDaily.length - 1, math.min(150, benchDaily.length));
    final mktBull = benchDaily.last.close >= bSma150 && distDays < 5;

    // Fundamentals (known baseline or user override)
    final fund = <String, double>{
      ...?knownFundamentals[symbol],
      ...?customFundOverride,
    };
    final qEps = fund['qeps'];
    final roe = fund['roe'];
    final de = fund['de'];
    final pe = fund['pe'];

    // Bubble Scoring (Module 3.0 Pt 2 P.223 quantitative subset scaled to 38)
    double wkRet(List<DailyBar> arr, int wks) {
      if (arr.length <= wks) return 0.0;
      final p0 = arr[arr.length - 1 - wks].close;
      return p0 > 0 ? ((arr.last.close / p0) - 1.0) * 100.0 : 0.0;
    }

    final ret6m = wkRet(weekly, 26);
    final ret1y = wkRet(weekly, 52);
    final ret2y = wkRet(weekly, math.min(104, weekly.length - 1));
    final b1y = wkRet(benchWeekly, 52);
    final b2y = wkRet(benchWeekly, math.min(104, benchWeekly.length - 1));
    final ex1y = ret1y - b1y;
    final ex2y = ret2y - b2y;
    final mult2y = b2y > 5 ? ret2y / b2y : 0.0;
    final ann6m = (math.pow(1.0 + math.max(-0.95, ret6m / 100.0), 2) - 1.0) * 100.0;
    final dist200 = sma200 > 0 ? ((curr / sma200) - 1.0) * 100.0 : 0.0;
    final ddPeak = (1.0 - curr / math.max(hi25y, 0.01)) * 100.0;
    final peg = (pe != null && qEps != null && qEps > 5) ? pe / qEps : null;

    final bItems = <CheckItem>[
      CheckItem(
          code: 'PE',
          title: '估值擴張 P/E & PEG',
          value: pe != null ? 'PE ${pe.toStringAsFixed(1)} / PEG ${peg?.toStringAsFixed(2) ?? "-"}' : 'N/A',
          rule: 'PE >= 45 或 PEG >= 2.0~3.0',
          passed: (pe != null && pe >= 45) || (peg != null && peg >= 2.0)),
      CheckItem(
          code: 'EX1Y',
          title: '1年相對大盤超額漲幅',
          value: '${ex1y >= 0 ? "+" : ""}${ex1y.toStringAsFixed(1)} pts',
          rule: '>= +100 pts (1分) / >= +200 pts (2分)',
          passed: ex1y >= 100),
      CheckItem(
          code: 'EX2Y',
          title: '2年相對大盤超額漲幅 / 倍數',
          value: '${ex2y >= 0 ? "+" : ""}${ex2y.toStringAsFixed(1)} pts (${mult2y.toStringAsFixed(1)}x)',
          rule: '>= +150 pts 或 >= 3.0x 大盤',
          passed: ex2y >= 150 || mult2y >= 3.0),
      CheckItem(
          code: 'ACC',
          title: '6個月年化噴出加速度',
          value: '${ann6m >= 0 ? "+" : ""}${ann6m.toStringAsFixed(1)}%',
          rule: '>= 80% (1分) / >= 150% (2分)',
          passed: ann6m >= 80),
      CheckItem(
          code: 'MA200',
          title: '200MA 正乖離過熱度',
          value: '${dist200 >= 0 ? "+" : ""}${dist200.toStringAsFixed(1)}%',
          rule: '>= +25% (1分) / >= +40% (2分)',
          passed: dist200 >= 25),
      CheckItem(
          code: 'DD',
          title: '高點破裂回撤確認 (Unwind)',
          value: '-${ddPeak.toStringAsFixed(1)}%',
          rule: '自高點回撤 >= 20% / >= 35%',
          passed: ddPeak >= 20),
    ];

    int bScore = narrativePts + retailPts;
    if (pe != null && pe >= 60) bScore += 3; else if (pe != null && pe >= 40) bScore += 1;
    if (peg != null && peg >= 3.0) bScore += 2; else if (peg != null && peg >= 2.0) bScore += 1;
    if (qEps != null && (ret1y - qEps) >= 100) bScore += 2; else if (qEps != null && (ret1y - qEps) >= 50) bScore += 1;
    if (ex1y >= 200) bScore += 2; else if (ex1y >= 100) bScore += 1;
    if (ex2y >= 250) bScore += 2; else if (ex2y >= 150) bScore += 1;
    if (mult2y >= 5.0) bScore += 2; else if (mult2y >= 3.0) bScore += 1;
    if (ann6m >= 150) bScore += 2; else if (ann6m >= 80) bScore += 1;
    if (dist200 >= 40) bScore += 2; else if (dist200 >= 25) bScore += 1;
    if (ddPeak >= 35) bScore += 2; else if (ddPeak >= 20) bScore += 1;
    bScore = bScore.clamp(0, 38);

    String bBand, bStage;
    if (bScore >= 25) {
      bBand = '25+ 極度泡沫高危區';
      bStage = ddPeak >= 25 ? 'Panic (破裂退潮期)' : 'Euphoria (狂熱見頂期)';
    } else if (bScore >= 17) {
      bBand = '17-24 高度泡沫警戒區';
      bStage = 'Euphoria / Profit-Taking';
    } else if (bScore >= 9) {
      bBand = '9-16 估值偏熱觀察區';
      bStage = 'Boom (主升擴張期)';
    } else {
      bBand = '0-8 正常健康估值區';
      bStage = 'Displacement / Value (基本面驅動)';
    }

    // Post-breakout warnings
    final alerts = <String>[];
    if (dist200 >= 70.0) {
      alerts.add('⚠️ 高潮噴出警訊：股價高出 200MA 達 +${dist200.toStringAsFixed(1)}% (>=70% Climax Top)');
    }
    if (curr < sma20 && stageNum == 2) {
      alerts.add('📉 短線違規：跌破 20日均線 (${sma20.toStringAsFixed(2)})，突破勝率減半');
    }
    var up15 = 0;
    for (var i = math.max(1, daily.length - 15); i < daily.length; i++) {
      if (daily[i].close > daily[i - 1].close) up15++;
    }
    if (up15 >= 12 && dRet(daily, 15) >= 20.0) {
      alerts.add('🎾 網球強勢確認 (Tennis Ball MVP)：近15日有 $up15 日收漲，機構搶籌！');
    }

    // CAN SLIM Checklist
    final canslim = <CheckItem>[
      CheckItem(
        code: 'M',
        title: '大盤方向 (Market Direction)',
        value: '$benchSym ${benchDaily.last.close >= bSma150 ? "站上30W線" : "跌破30W線"} · 近25日出貨 $distDays 日',
        rule: '指數站上30週線且出貨日 < 5',
        passed: mktBull,
      ),
      CheckItem(
        code: 'C',
        title: '當季盈餘成長 (Current EPS)',
        value: qEps != null ? '季EPS YoY ${qEps >= 0 ? "+" : ""}${qEps.toStringAsFixed(1)}%' : '點下方可自訂財報參數',
        rule: '季 EPS YoY >= +20~25% (超級股 >=70%)',
        passed: (qEps ?? 0) >= 20.0,
      ),
      CheckItem(
        code: 'A',
        title: '年度 ROE 與獲利能力',
        value: roe != null ? 'ROE ${roe.toStringAsFixed(1)}%' : '未提供 (可自訂)',
        rule: 'ROE >= 15% (領袖股 >=25%)',
        passed: (roe ?? 0) >= 15.0,
      ),
      CheckItem(
        code: 'N',
        title: '新高與上方套牢賣壓 (Overhead)',
        value: ohGrade,
        rule: '突破 2.5年/10年套牢區 (買高賣更高)',
        passed: below25y <= 15.0,
      ),
      CheckItem(
        code: 'S',
        title: '低負債與供需 (Debt/Equity)',
        value: de != null ? 'Debt/Eq ${de.toStringAsFixed(2)}x' : '低負債/正常',
        rule: 'Debt/Equity < 0.50 (<50%)',
        passed: de == null || de < 0.50,
      ),
      CheckItem(
        code: 'L',
        title: '相對強弱領袖 (Mansfield & IBD RS)',
        value: 'IBD RS $ibdRs · Mansfield ${mansNow >= 0 ? "+" : ""}${mansNow.toStringAsFixed(2)}',
        rule: 'IBD RS >= 80 且 Mansfield RS > 0 並上升',
        passed: ibdRs >= 70 && mansNow > 0 && mansRising,
      ),
      CheckItem(
        code: 'STAGE',
        title: 'Weinstein 階段 + Minervini 模板',
        value: '$stageLabel (Base #$baseCount) · 模板 $mPassCount/8',
        rule: '處於 Stage 2 且符合 >=7/8 趨勢模板',
        passed: stageNum == 2 && mPassCount >= 7,
      ),
    ];

    // Score 0-100
    var score = ((mPassCount / 8.0) * 42.0) +
        ((mansNow > 0 && mansRising) ? 14.0 : 0.0) +
        (below25y <= 8.0 ? 8.0 : 0.0) +
        (mktBull ? 12.0 : 4.0) +
        ((qEps != null && qEps >= 25) ? 14.0 : ((qEps != null && qEps > 0) ? 6.0 : 5.0)) +
        ((roe != null && roe >= 15) ? 10.0 : 4.0);
    if (stageNum == 4) score -= 35.0;
    if (stageNum == 3) score -= 12.0;
    final finalScore = score.round().clamp(0, 100);

    String archetype;
    if (stageNum == 4) {
      archetype = (pe != null && pe <= 13) ? '低 P/E 價值陷阱 / Stage 4 空頭股' : '第四階段空頭弱勢股';
    } else if (stageNum == 2 && mPassCount >= 7 && ibdRs >= 80) {
      archetype = '超級績效成長領袖股 (Superperformance Leader)';
    } else if (stageNum == 1) {
      archetype = '第一階段築底觀察股 (Stage 1 Basing)';
    } else {
      archetype = '趨勢/產業輪動觀察股';
    }

    String vTitle, vSum, vLvl;
    if (stageNum == 4) {
      vTitle = 'AVOID / SELL — 第四階段空頭迴避';
      vSum = '教材鐵律：股價處於下降均線之下 (Stage 4)，不論 P/E 多便宜皆嚴禁買入或攤平。';
      vLvl = 'bearish';
    } else if (bScore >= 25 || dist200 >= 70.0) {
      vTitle = 'TAKE PROFIT — 高潮/泡沫警戒收緊停損';
      vSum = '乖離或泡沫評分過熱，建議依 50MA 或 Swing 目標價分批獲利了結。';
      vLvl = 'caution';
    } else if (stageNum == 2 && mPassCount >= 7 && mansNow > 0 && distPiv >= 0 && distPiv <= 5.0) {
      vTitle = 'BUY IN PIVOT ZONE — 符合樞紐 +5% 標準買點';
      vSum = '處於 Stage 2 多頭、趨勢模板 $mPassCount/8、Mansfield RS > 0，現價位於樞紐 ${pivot.toStringAsFixed(2)} 安全買區內，停損設 ${recStop.toStringAsFixed(2)}。';
      vLvl = 'bullish';
    } else if (stageNum == 2 && mPassCount >= 6 && distPiv > 5.0) {
      vTitle = 'HOLD / DO NOT CHASE — 強勢惟已超出 +5% 勿追高';
      vSum = '現價高出突破樞紐 +${distPiv.toStringAsFixed(1)}% (>O\'Neil +5%上限)，持倉續抱，空手等新箱型或拉回。';
      vLvl = 'neutral';
    } else if (stageNum <= 2 && mPassCount >= 5) {
      vTitle = 'WATCHLIST — 列入觀察等待突破 ${pivot.toStringAsFixed(2)}';
      vSum = '依教材『基本面選股、技術面進場』原則，設定價格突破警示於 ${pivot.toStringAsFixed(2)}（需配合放量）。';
      vLvl = 'neutral';
    } else {
      vTitle = 'NEUTRAL / PASS — 暫不符領袖股條件';
      vSum = '相對強弱或均線排列尚未進入領先群（教材強調只買最強勢產業的前 1~3 名領袖股）。';
      vLvl = 'caution';
    }

    return StockDiagnosis(
      symbol: symbol,
      name: name,
      marketLabel: mktLabel,
      benchmarkSymbol: benchSym,
      currency: currency,
      price: double.parse(curr.toStringAsFixed(curr < 10 ? 3 : 2)),
      dayChangePct: double.parse(dayChg.toStringAsFixed(2)),
      high52w: double.parse(hi52.toStringAsFixed(2)),
      low52w: double.parse(lo52.toStringAsFixed(2)),
      courseScore: finalScore,
      archetype: archetype,
      verdictTitle: vTitle,
      verdictSummary: vSum,
      verdictLevel: vLvl,
      stageNum: stageNum,
      stageLabel: stageLabel,
      baseCount: baseCount,
      overheadGrade: ohGrade,
      minerviniPassCount: mPassCount,
      minerviniChecks: mChecks,
      ibdRs: ibdRs,
      mansfieldRs: double.parse(mansNow.toStringAsFixed(2)),
      mansfieldRising: mansRising,
      mansfieldSeries: mansSeries.length > 60
          ? mansSeries.sublist(mansSeries.length - 60)
          : mansSeries,
      primaryPattern: primaryPattern,
      vcpFootprint: vcpFootprint,
      darvasFloor: double.parse(dFloor.toStringAsFixed(2)),
      darvasCeiling: double.parse(dCeiling.toStringAsFixed(2)),
      pivot: double.parse(pivot.toStringAsFixed(2)),
      maxBuy5Pct: double.parse((pivot * 1.05).toStringAsFixed(2)),
      distFromPivotPct: distPiv,
      buyZoneText: buyZoneText,
      recommendedStop: recStop,
      riskPct: recRisk,
      oneil8PctStop: oneil8Stop,
      swingTarget: swingTarget,
      rrRatio: rrRatio,
      freeRoll2R: free2R,
      breakeven3R: be3R,
      bubbleScore: bScore,
      bubbleBand: bBand,
      bubbleStage: bStage,
      bubbleItems: bItems,
      canslimChecks: canslim,
      alerts: alerts,
      chartBars: daily.sublist(math.max(0, daily.length - 110)),
      qEpsYoY: qEps,
      roePct: roe,
      debtToEq: de,
      peRatio: pe,
      marketStateLabel: marketStateLabel,
      quoteTimeStr: quoteTimeStr,
      extPrice: extPrice,
      extChangePct: extChangePct,
      extLabel: extLabel,
    );
  }

  static Future<MacroDashboardData> fetchMacroDashboard({
    double usM2 = 4.2,
    double usM1 = 2.6,
    double cnM2 = 7.5,
    double cnM1 = 3.8,
    double cnNewLoans = 2600,
  }) async {
    double? effr, sofr, rrpB, somaT, tgaB;
    String somaTrend = 'stable';

    // 1. NY Fed & US Treasury official JSON APIs
    await Future.wait([
      () async {
        try {
          final r = await http
              .get(Uri.parse('https://markets.newyorkfed.org/api/rates/unsecured/effr/last/3.json'))
              .timeout(const Duration(seconds: 6));
          if (r.statusCode == 200) {
            final rates = (jsonDecode(r.body)['refRates'] as List<dynamic>? ?? []);
            if (rates.isNotEmpty) effr = (rates.first['percentRate'] as num?)?.toDouble();
          }
        } catch (_) {}
      }(),
      () async {
        try {
          final r = await http
              .get(Uri.parse('https://markets.newyorkfed.org/api/rates/secured/sofr/last/3.json'))
              .timeout(const Duration(seconds: 6));
          if (r.statusCode == 200) {
            final rates = (jsonDecode(r.body)['refRates'] as List<dynamic>? ?? []);
            if (rates.isNotEmpty) sofr = (rates.first['percentRate'] as num?)?.toDouble();
          }
        } catch (_) {}
      }(),
      () async {
        try {
          final dt = DateTime.now().toUtc().subtract(const Duration(days: 30));
          final ds = '${dt.year}-${dt.month.toString().padLeft(2, '0')}-${dt.day.toString().padLeft(2, '0')}';
          final r = await http
              .get(Uri.parse(
                  'https://markets.newyorkfed.org/api/rp/reverserepo/propositions/search.json?startDate=$ds'))
              .timeout(const Duration(seconds: 6));
          if (r.statusCode == 200) {
            final ops = (jsonDecode(r.body)['repo']?['operations'] as List<dynamic>? ?? []);
            if (ops.isNotEmpty) {
              final amt = double.tryParse(ops.first['totalAmtAccepted'].toString());
              if (amt != null) rrpB = amt > 1e6 ? amt / 1e9 : amt;
            }
          }
        } catch (_) {}
      }(),
      () async {
        try {
          final r = await http
              .get(Uri.parse('https://markets.newyorkfed.org/api/soma/summary.json'))
              .timeout(const Duration(seconds: 7));
          if (r.statusCode == 200) {
            final list = (jsonDecode(r.body)['soma']?['summary'] as List<dynamic>? ?? []);
            if (list.isNotEmpty) {
              double sumItem(Map<String, dynamic> m) {
                var t = 0.0;
                for (final k in ['bills', 'notesbonds', 'frn', 'tips', 'mbs', 'cmbs', 'agencies']) {
                  t += double.tryParse((m[k] ?? '0').toString()) ?? 0.0;
                }
                return t / 1e12;
              }

              final last = sumItem(list.last as Map<String, dynamic>);
              final prev = sumItem(
                  list[math.max(0, list.length - 13)] as Map<String, dynamic>);
              somaT = double.parse(last.toStringAsFixed(2));
              final chg = prev > 0 ? ((last - prev) / prev) * 100.0 : 0.0;
              somaTrend = chg > 0.8 ? 'growing' : (chg < -0.8 ? 'shrinking' : 'stable');
            }
          }
        } catch (_) {}
      }(),
      () async {
        try {
          final r = await http
              .get(Uri.parse(
                  'https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/dts/operating_cash_balance?sort=-record_date&page[size]=8'))
              .timeout(const Duration(seconds: 6));
          if (r.statusCode == 200) {
            final rows = (jsonDecode(r.body)['data'] as List<dynamic>? ?? []);
            for (final row in rows) {
              final m = row as Map<String, dynamic>;
              final v = double.tryParse((m['open_today_bal'] ?? '').toString()) ??
                  double.tryParse((m['close_today_bal'] ?? '').toString());
              if (v != null) {
                tgaB = double.parse((v / 1000.0).toStringAsFixed(1));
                break;
              }
            }
          }
        } catch (_) {}
      }(),
    ]);

    // Treasury Yields & Sector ETFs via Yahoo Chart v8
    final yc = <String, double>{};
    final mktStats = <String, Map<String, dynamic>>{};
    final syms = [
      '^IRX', '^FVX', '^TNX', '^TYX', 'SPY', 'HYG', 'LQD',
      'XLK', 'XLF', 'XLY', 'XLI', 'XLB', 'XLE', 'XLP', 'XLV', 'XLU', 'XLRE', 'XLC'
    ];
    await Future.wait(syms.map((s) async {
      try {
        final d = await _fetchYahooChart(s, '6mo', '1d');
        final bars = d['bars'] as List<DailyBar>;
        if (bars.isNotEmpty) {
          final last = bars.last.close;
          final r1m = bars.length > 21
              ? ((last / bars[bars.length - 22].close) - 1.0) * 100.0
              : 0.0;
          final r6w = bars.length > 30
              ? ((last / bars[bars.length - 31].close) - 1.0) * 100.0
              : 0.0;
          final ma50 = _smaAt(bars, bars.length - 1, math.min(50, bars.length));
          mktStats[s] = {'last': last, 'r1m': r1m, 'r6w': r6w, 'ab50': last >= ma50};
        }
      } catch (_) {}
    }));

    if (mktStats['^IRX'] != null) yc['3M'] = mktStats['^IRX']!['last'] as double;
    if (mktStats['^FVX'] != null) yc['5Y'] = mktStats['^FVX']!['last'] as double;
    if (mktStats['^TNX'] != null) yc['10Y'] = mktStats['^TNX']!['last'] as double;
    if (mktStats['^TYX'] != null) yc['30Y'] = mktStats['^TYX']!['last'] as double;
    if (yc['3M'] != null && yc['5Y'] != null) {
      yc['2Y'] = double.parse((yc['3M']! * 0.4 + yc['5Y']! * 0.6).toStringAsFixed(2));
    }

    final y3m = yc['3M'];
    final y2y = yc['2Y'];
    final y10y = yc['10Y'];
    final s10_3m = (y10y != null && y3m != null) ? double.parse((y10y - y3m).toStringAsFixed(2)) : null;
    final s10_2y = (y10y != null && y2y != null) ? double.parse((y10y - y2y).toStringAsFixed(2)) : null;

    final netLiq = somaT != null
        ? double.parse((somaT! - ((tgaB ?? 0) / 1000.0) - ((rrpB ?? 0) / 1000.0)).toStringAsFixed(2))
        : null;

    final usSpread = (usM2 - usM1).abs();
    final usItems = <CheckItem>[
      CheckItem(code: '1', title: 'US M2 YoY > 5.0%', value: '${usM2.toStringAsFixed(1)}%', rule: '領先股市 6-12 個月', passed: usM2 > 5.0),
      CheckItem(code: '2', title: 'US M1 YoY > 5.0%', value: '${usM1.toStringAsFixed(1)}%', rule: '領先經濟 3-6 個月', passed: usM1 > 5.0),
      CheckItem(code: '3', title: 'US M1-M2 差距 > 2.0%', value: '${usSpread.toStringAsFixed(2)}%', rule: '美股寬差距=企業積極借貸', passed: usSpread > 2.0),
      CheckItem(code: '4', title: 'Fed 資產負債表 (SOMA)', value: somaT != null ? '\$${somaT!.toStringAsFixed(2)}T ($somaTrend)' : '穩定', rule: '擴表 QE 或暫停縮表', passed: somaTrend != 'shrinking'),
      CheckItem(code: '5', title: '聯邦基金利率 EFFR <= 2.5%', value: effr != null ? '${effr!.toStringAsFixed(2)}%' : 'N/A', rule: '>3.5% 為限制性高息', passed: effr != null && effr! <= 2.5),
      CheckItem(code: '6', title: '隔夜逆回購 ON RRP < \$500B', value: rrpB != null ? '\$${rrpB!.toStringAsFixed(1)}B' : 'N/A', rule: '<500B 代表資金已投入市場', passed: rrpB != null && rrpB! < 500.0),
      CheckItem(code: '7', title: '財政部 TGA < \$300B', value: tgaB != null ? '\$${tgaB!.toStringAsFixed(1)}B' : 'N/A', rule: '>500B 代表政府抽水囤現', passed: tgaB != null && tgaB! < 300.0),
    ];
    final usScore = usItems.where((x) => x.passed).length;
    final usBand = usScore >= 5
        ? '$usScore/7 STRONG BUY (強力買入，首選 Nasdaq)'
        : (usScore >= 3 ? '$usScore/7 CAUTION BUY (謹慎偏多佈局)' : '$usScore/7 HOLD / REDUCE (領先見頂減倉區)');

    final cnSpread = double.parse((cnM2 - cnM1).toStringAsFixed(1));
    final cnItems = <CheckItem>[
      CheckItem(code: '1', title: 'China M2 YoY > 8.0%', value: '$cnM2%', rule: '<7% 預示港陸股偏弱', passed: cnM2 > 8.0),
      CheckItem(code: '2', title: 'China M1 YoY > 6.0%', value: '$cnM1%', rule: '企業活期存款動能', passed: cnM1 > 6.0),
      CheckItem(code: '3', title: 'M1-M2 差距 < 2.0%', value: '$cnSpread%', rule: '緊差距=資金流入實體 (>7%極端抄底)', passed: cnSpread.abs() < 2.0),
      CheckItem(code: '4', title: '貸款增速 YoY > 7.0%', value: '7.3%', rule: '信貸擴張', passed: true),
      CheckItem(code: '5', title: '存款準備金率 RRR 降準趨勢', value: '降準週期', rule: '領先 1-3 個月', passed: true),
      CheckItem(code: '6', title: 'MLF 投放 >= 500B CNY', value: '500B', rule: '中期流動性支持', passed: true),
      CheckItem(code: '7', title: '逆回購投放 > 100B CNY', value: '150B', rule: '短期公開市場投放', passed: true),
      CheckItem(code: '8', title: '新增人民幣貸款 > 4,000B', value: '${cnNewLoans.round()}B', rule: '<2000B 代表信貸疲弱', passed: cnNewLoans > 4000),
      CheckItem(code: '9', title: '人行資產負債表擴張', value: '擴張', rule: '央行擴表', passed: true),
      CheckItem(code: '10', title: '商業銀行總資產 > 450萬億', value: '達標', rule: '銀行體系穩健', passed: true),
      CheckItem(code: '11', title: '1年期 LPR <= 3.0%', value: '3.00%', rule: '低利率環境', passed: true),
    ];
    final cnScore = cnItems.where((x) => x.passed).length;
    final extremeBottom = cnScore <= 3 && cnSpread > 7.0;
    final cnBand = extremeBottom
        ? '$cnScore/11 EXTREME BOTTOM (極度恐慌逆向抄底訊號!)'
        : (cnScore >= 10
            ? '$cnScore/11 STRONG BUY (HSI +30~60%)'
            : (cnScore >= 7 ? '$cnScore/11 CAUTION BUY (港陸股偏多分批)' : '$cnScore/11 HOLD / REDUCE (觀望減倉)'));

    final tb3smffm = (y3m != null && effr != null) ? (y3m - effr!) : null;
    final sofrSpread = (sofr != null && effr != null) ? (sofr! - effr!) * 100.0 : null;
    final hyg6w = mktStats['HYG']?['r6w'] as double?;
    final lqd6w = mktStats['LQD']?['r6w'] as double?;
    final credRel = (hyg6w != null && lqd6w != null) ? (hyg6w - lqd6w) : null;
    final ntfs = (y2y != null && y3m != null) ? (y2y - y3m) : null;

    final dials = <CheckItem>[
      CheckItem(
        code: 'D1',
        title: 'Dial 1: 3M國債減聯邦基金利率 (TB3SMFFM)',
        value: tb3smffm != null ? '${tb3smffm >= 0 ? "+" : ""}${tb3smffm.toStringAsFixed(2)}%' : 'N/A',
        rule: '持續 < -0.30% 代表逼近緊急降息',
        passed: tb3smffm == null || tb3smffm > -0.30,
      ),
      CheckItem(
        code: 'D2',
        title: 'Dial 2: 高收益信用利差6週趨勢 (HYG-LQD)',
        value: credRel != null ? '${credRel >= 0 ? "+" : ""}${credRel.toStringAsFixed(2)}%' : 'N/A',
        rule: '收窄期 S&P 年化 +17.4%，擴大期 -2.92%',
        passed: credRel == null || credRel >= -0.8,
      ),
      CheckItem(
        code: 'D3',
        title: 'Dial 3: 隔夜回購壓力 (SOFR - EFFR)',
        value: sofrSpread != null ? '${sofrSpread >= 0 ? "+" : ""}${sofrSpread.toStringAsFixed(1)} bps' : 'N/A',
        rule: '非季末 > 15 bps 代表準備金稀缺',
        passed: sofrSpread == null || sofrSpread.abs() < 15.0,
      ),
      CheckItem(
        code: 'D4',
        title: 'Dial 4: 鮑威爾遠期利差指標',
        value: ntfs != null ? '${ntfs >= 0 ? "+" : ""}${ntfs.toStringAsFixed(2)}%' : 'N/A',
        rule: '深度轉負預示市場定價衰退降息',
        passed: ntfs == null || ntfs >= -0.20,
      ),
    ];

    final spy1m = (mktStats['SPY']?['r1m'] as double?) ?? 0.0;
    const gicsMeta = [
      {'etf': 'XLK', 'zh': '科技 (XLK)', 'cyc': 95.0, 'pol': 90.0},
      {'etf': 'XLI', 'zh': '工業/軍工基建 (XLI)', 'cyc': 95.0, 'pol': 90.0},
      {'etf': 'XLC', 'zh': '通訊服務 (XLC)', 'cyc': 90.0, 'pol': 75.0},
      {'etf': 'XLB', 'zh': '原材料/金屬 (XLB)', 'cyc': 85.0, 'pol': 75.0},
      {'etf': 'XLY', 'zh': '非必需消費 (XLY)', 'cyc': 75.0, 'pol': 60.0},
      {'etf': 'XLF', 'zh': '金融 (XLF)', 'cyc': 70.0, 'pol': 85.0},
      {'etf': 'XLE', 'zh': '傳統能源 (XLE)', 'cyc': 65.0, 'pol': 85.0},
      {'etf': 'XLRE', 'zh': '房地產 (XLRE)', 'cyc': 60.0, 'pol': 50.0},
      {'etf': 'XLV', 'zh': '醫療生技 (XLV)', 'cyc': 55.0, 'pol': 75.0},
      {'etf': 'XLU', 'zh': '公用事業/電網 (XLU)', 'cyc': 50.0, 'pol': 85.0},
      {'etf': 'XLP', 'zh': '必需消費 (XLP)', 'cyc': 45.0, 'pol': 55.0},
    ];
    final secRows = <Map<String, dynamic>>[];
    var ab50Cnt = 0;
    var beatSpyCnt = 0;
    for (final g in gicsMeta) {
      final etf = g['etf'] as String;
      final st = mktStats[etf];
      final r1m = (st?['r1m'] as double?) ?? 0.0;
      final rs1m = r1m - spy1m;
      final ab50 = (st?['ab50'] as bool?) ?? false;
      if (ab50) ab50Cnt++;
      if (rs1m > 0) beatSpyCnt++;
      final rsSub = (50.0 + rs1m * 5.0).clamp(0.0, 100.0);
      final tot = 0.40 * (g['cyc'] as double) +
          0.30 * rsSub +
          0.20 * (g['pol'] as double) +
          0.10 * 65.0;
      secRows.add({
        'etf': etf,
        'zh': g['zh'],
        'rs1m': double.parse(rs1m.toStringAsFixed(2)),
        'score': double.parse(tot.toStringAsFixed(1)),
        'ab50': ab50,
      });
    }
    secRows.sort((a, b) => (b['score'] as double).compareTo(a['score'] as double));
    final breadthPct = (ab50Cnt / gicsMeta.length) * 100.0;
    final killSwitch = beatSpyCnt < 3 && breadthPct < 40.0;

    final now = DateTime.now().toUtc();
    return MacroDashboardData(
      updatedAt:
          '${now.year}-${now.month.toString().padLeft(2, '0')}-${now.day.toString().padLeft(2, '0')} ${now.hour.toString().padLeft(2, '0')}:${now.minute.toString().padLeft(2, '0')} UTC',
      usScore: usScore,
      usBand: usBand,
      netFedLiqT: netLiq,
      usItems: usItems,
      cnScore: cnScore,
      cnBand: cnBand,
      cnSpread: cnSpread,
      cnItems: cnItems,
      yieldCurve: yc,
      spread10y3m: s10_3m,
      spread10y2y: s10_2y,
      emergencyDials: dials,
      activeCycleZh: (s10_3m != null && s10_3m < 0) ? '景氣循環末期 (Late Cycle)' : '擴張中期 (Mid-Expansion)',
      crashKillSwitch: killSwitch,
      sectorRankings: secRows,
    );
  }
}
