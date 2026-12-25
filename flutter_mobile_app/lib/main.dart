import 'dart:async';
import 'dart:math' as math;
import 'package:flutter/material.dart';
import 'course_engine.dart';

void main() {
  runApp(const StockCourseMobileApp());
}

class StockCourseMobileApp extends StatefulWidget {
  const StockCourseMobileApp({super.key});

  @override
  State<StockCourseMobileApp> createState() => _StockCourseMobileAppState();
}

class _StockCourseMobileAppState extends State<StockCourseMobileApp> {
  ThemeMode _themeMode = ThemeMode.dark;

  void _toggleTheme() {
    setState(() {
      _themeMode =
          _themeMode == ThemeMode.dark ? ThemeMode.light : ThemeMode.dark;
    });
  }

  @override
  Widget build(BuildContext context) {
    final lightScheme = ColorScheme.fromSeed(
      seedColor: const Color(0xFF135399),
      brightness: Brightness.light,
    );
    final darkScheme = ColorScheme.fromSeed(
      seedColor: const Color(0xFF38BDF8),
      brightness: Brightness.dark,
    );

    return MaterialApp(
      title: '股票教材實戰',
      debugShowCheckedModeBanner: false,
      themeMode: _themeMode,
      theme: ThemeData(
        useMaterial3: true,
        colorScheme: lightScheme,
        scaffoldBackgroundColor: const Color(0xFFF7F6F2),
        cardTheme: CardThemeData(
          elevation: 0,
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(14),
            side: BorderSide(color: Colors.blueGrey.withValues(alpha: 0.16)),
          ),
        ),
      ),
      darkTheme: ThemeData(
        useMaterial3: true,
        colorScheme: darkScheme,
        scaffoldBackgroundColor: const Color(0xFF0F131A),
        cardTheme: CardThemeData(
          color: const Color(0xFF171C26),
          elevation: 0,
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(14),
            side: BorderSide(color: Colors.white.withValues(alpha: 0.10)),
          ),
        ),
      ),
      home: HomeShell(
        isDark: _themeMode == ThemeMode.dark,
        onToggleTheme: _toggleTheme,
      ),
    );
  }
}

class HomeShell extends StatefulWidget {
  final bool isDark;
  final VoidCallback onToggleTheme;

  const HomeShell({
    super.key,
    required this.isDark,
    required this.onToggleTheme,
  });

  @override
  State<HomeShell> createState() => _HomeShellState();
}

class _HomeShellState extends State<HomeShell> with WidgetsBindingObserver {
  int _tabIndex = 0;
  final TextEditingController _searchCtrl = TextEditingController(text: 'PLTR');

  bool _loadingStock = false;
  String? _stockError;
  StockDiagnosis? _stock;
  int? _hoverBarIndex;

  bool _autoRefresh = true;
  bool _silentRefreshing = false;
  Timer? _liveTimer;
  Timer? _flashTimer;
  DateTime? _lastSyncTime;
  int _flashDir = 0; // 1 = up, -1 = down, 0 = none

  int _narrativePts = 0;
  int _retailPts = 0;
  final Map<String, Map<String, double>> _fundOverrides = {};

  final List<String> _watchlist = [
    'PLTR',
    'AVGO',
    'AAPL',
    'NVDA',
    '0700.HK',
    '2330.TW',
    'WDC',
    '0005.HK',
  ];
  bool _loadingWatchlist = false;
  List<StockDiagnosis> _watchlistResults = [];

  bool _loadingMacro = false;
  MacroDashboardData? _macro;
  double _usM2 = 4.2;
  double _usM1 = 2.6;
  double _cnM2 = 7.5;
  double _cnM1 = 3.8;

  // Calculators state
  final TextEditingController _cSymCtrl = TextEditingController(text: '3690.HK 美團');
  final TextEditingController _cPriceCtrl = TextEditingController(text: '168.5');
  final TextEditingController _cPivCtrl = TextEditingController(text: '170.0');
  final TextEditingController _cLowCtrl = TextEditingController(text: '157.0');
  final TextEditingController _cMa50Ctrl = TextEditingController(text: '160.0');
  final TextEditingController _cMa200Ctrl = TextEditingController(text: '138.0');

  final TextEditingController _pS1Ctrl = TextEditingController(text: '1000');
  final TextEditingController _pP1Ctrl = TextEditingController(text: '210.97');
  final TextEditingController _pL1Ctrl = TextEditingController(text: '193.88');
  final TextEditingController _pS2Ctrl = TextEditingController(text: '500');
  final TextEditingController _pP2Ctrl = TextEditingController(text: '223.60');

  final TextEditingController _wExpCtrl = TextEditingController(text: '25000');
  final TextEditingController _wCurCtrl = TextEditingController(text: '300000');
  final TextEditingController _wPmtCtrl = TextEditingController(text: '15000');
  final TextEditingController _wYrsCtrl = TextEditingController(text: '20');

  static const List<Map<String, String>> _presets = [
    {'sym': 'PLTR', 'lbl': 'PLTR'},
    {'sym': 'AVGO', 'lbl': 'AVGO 博通'},
    {'sym': 'AAPL', 'lbl': 'AAPL 蘋果'},
    {'sym': 'NVDA', 'lbl': 'NVDA 輝達'},
    {'sym': 'MSFT', 'lbl': 'MSFT 微軟'},
    {'sym': 'TSLA', 'lbl': 'TSLA 特斯拉'},
    {'sym': 'WDC', 'lbl': 'WDC 西部數據'},
    {'sym': '0700.HK', 'lbl': '0700 騰訊'},
    {'sym': '9988.HK', 'lbl': '9988 阿里'},
    {'sym': '3690.HK', 'lbl': '3690 美團'},
    {'sym': '1810.HK', 'lbl': '1810 小米'},
    {'sym': '1211.HK', 'lbl': '1211 比亞迪'},
    {'sym': '0005.HK', 'lbl': '0005 滙豐'},
    {'sym': '2330.TW', 'lbl': '2330 台積電'},
    {'sym': '2454.TW', 'lbl': '2454 聯發科'},
  ];

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    _loadStock('PLTR');
    _startOrStopTimer();
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    _liveTimer?.cancel();
    _flashTimer?.cancel();
    super.dispose();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.paused || state == AppLifecycleState.inactive) {
      _liveTimer?.cancel();
      _liveTimer = null;
    } else if (state == AppLifecycleState.resumed) {
      _startOrStopTimer();
      if (_autoRefresh) {
        _refreshLiveSilent();
      }
    }
  }

  void _startOrStopTimer() {
    _liveTimer?.cancel();
    _liveTimer = null;
    if (_autoRefresh) {
      _liveTimer = Timer.periodic(const Duration(seconds: 15), (_) {
        _refreshLiveSilent();
      });
    }
  }

  void _toggleAutoRefresh() {
    setState(() {
      _autoRefresh = !_autoRefresh;
    });
    _startOrStopTimer();
    if (_autoRefresh) {
      _refreshLiveSilent();
    }
  }

  String _fmtSyncClock(DateTime? dt) {
    if (dt == null) return '--:--:--';
    final hh = dt.hour.toString().padLeft(2, '0');
    final mm = dt.minute.toString().padLeft(2, '0');
    final ss = dt.second.toString().padLeft(2, '0');
    return '$hh:$mm:$ss';
  }

  Future<void> _refreshLiveSilent() async {
    if (_silentRefreshing || _loadingStock || _stock == null) return;
    final sym = _stock!.symbol;
    final oldPrice = _stock!.price;
    setState(() => _silentRefreshing = true);
    try {
      final diag = await CourseEngine.analyzeStock(
        sym,
        narrativePts: _narrativePts,
        retailPts: _retailPts,
        customFundOverride: _fundOverrides[sym],
      );
      if (!mounted) return;
      final dir = diag.price > oldPrice
          ? 1
          : (diag.price < oldPrice ? -1 : 0);
      setState(() {
        _stock = diag;
        _lastSyncTime = DateTime.now();
        _flashDir = dir;
      });
      if (dir != 0) {
        _flashTimer?.cancel();
        _flashTimer = Timer(const Duration(milliseconds: 1100), () {
          if (mounted) setState(() => _flashDir = 0);
        });
      }
      if (_tabIndex == 3 && !_loadingMacro) {
        _loadMacro();
      }
    } catch (_) {
    } finally {
      if (mounted) setState(() => _silentRefreshing = false);
    }
  }

  Future<void> _loadStock(String query) async {
    if (query.trim().isEmpty) return;
    setState(() {
      _loadingStock = true;
      _stockError = null;
      _hoverBarIndex = null;
    });
    try {
      final sym = await CourseEngine.resolveSymbol(query);
      final diag = await CourseEngine.analyzeStock(
        sym,
        narrativePts: _narrativePts,
        retailPts: _retailPts,
        customFundOverride: _fundOverrides[sym],
      );
      if (!mounted) return;
      setState(() {
        _stock = diag;
        _lastSyncTime = DateTime.now();
        _searchCtrl.text = diag.symbol;
        _pP1Ctrl.text = diag.pivot.toStringAsFixed(2);
        _pL1Ctrl.text = diag.recommendedStop.toStringAsFixed(2);
        _pP2Ctrl.text = (diag.pivot * 1.06).toStringAsFixed(2);
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _stockError = e.toString().replaceAll('Exception: ', '');
      });
    } finally {
      if (mounted) {
        setState(() {
          _loadingStock = false;
        });
      }
    }
  }

  Future<void> _scanWatchlist() async {
    setState(() => _loadingWatchlist = true);
    final out = <StockDiagnosis>[];
    for (final sym in _watchlist) {
      try {
        final d = await CourseEngine.analyzeStock(
          sym,
          customFundOverride: _fundOverrides[sym],
        );
        out.add(d);
      } catch (_) {}
    }
    out.sort((a, b) => b.courseScore.compareTo(a.courseScore));
    if (!mounted) return;
    setState(() {
      _watchlistResults = out;
      _loadingWatchlist = false;
    });
  }

  Future<void> _loadMacro() async {
    setState(() => _loadingMacro = true);
    try {
      final m = await CourseEngine.fetchMacroDashboard(
        usM2: _usM2,
        usM1: _usM1,
        cnM2: _cnM2,
        cnM1: _cnM1,
      );
      if (!mounted) return;
      setState(() => _macro = m);
    } catch (_) {
    } finally {
      if (mounted) setState(() => _loadingMacro = false);
    }
  }

  void _toggleStarCurrent() {
    final s = _stock?.symbol;
    if (s == null) return;
    setState(() {
      if (_watchlist.contains(s)) {
        _watchlist.remove(s);
      } else {
        _watchlist.insert(0, s);
      }
    });
  }

  void _openFundOverrideSheet() {
    final d = _stock;
    if (d == null) return;
    final epsCtrl = TextEditingController(text: (d.qEpsYoY ?? 25.0).toString());
    final roeCtrl = TextEditingController(text: (d.roePct ?? 18.0).toString());
    final deCtrl = TextEditingController(text: (d.debtToEq ?? 0.25).toString());
    final peCtrl = TextEditingController(text: (d.peRatio ?? 22.0).toString());

    showModalBottomSheet(
      context: context,
      isScrollControlled: true,
      builder: (ctx) {
        return Padding(
          padding: EdgeInsets.only(
            left: 16,
            right: 16,
            top: 16,
            bottom: MediaQuery.of(ctx).viewInsets.bottom + 20,
          ),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text('微調 ${d.symbol} 最新財報參數',
                  style: const TextStyle(fontSize: 16, fontWeight: FontWeight.bold)),
              const SizedBox(height: 6),
              const Text('如查詢冷門個股，可在此輸入券商 App 顯示之最新季 EPS 增速與 ROE 重新計分：',
                  style: TextStyle(fontSize: 12)),
              const SizedBox(height: 12),
              Row(
                children: [
                  Expanded(child: _numField('季 EPS YoY (%)', epsCtrl)),
                  const SizedBox(width: 10),
                  Expanded(child: _numField('ROE (%)', roeCtrl)),
                ],
              ),
              const SizedBox(height: 10),
              Row(
                children: [
                  Expanded(child: _numField('Debt/Equity (倍)', deCtrl)),
                  const SizedBox(width: 10),
                  Expanded(child: _numField('P/E 本益比', peCtrl)),
                ],
              ),
              const SizedBox(height: 14),
              SizedBox(
                width: double.infinity,
                child: FilledButton(
                  onPressed: () {
                    _fundOverrides[d.symbol] = {
                      'qeps': double.tryParse(epsCtrl.text) ?? 0.0,
                      'roe': double.tryParse(roeCtrl.text) ?? 0.0,
                      'de': double.tryParse(deCtrl.text) ?? 0.0,
                      'pe': double.tryParse(peCtrl.text) ?? 20.0,
                    };
                    Navigator.pop(ctx);
                    _loadStock(d.symbol);
                  },
                  child: const Text('套用並重新評分'),
                ),
              ),
            ],
          ),
        );
      },
    );
  }

  Widget _numField(String label, TextEditingController ctrl, {VoidCallback? onChanged}) {
    return TextField(
      controller: ctrl,
      keyboardType: const TextInputType.numberWithOptions(decimal: true, signed: true),
      style: const TextStyle(fontSize: 13, fontFamily: 'monospace'),
      onChanged: (_) => onChanged?.call(),
      decoration: InputDecoration(
        labelText: label,
        labelStyle: const TextStyle(fontSize: 12),
        isDense: true,
        border: OutlineInputBorder(borderRadius: BorderRadius.circular(10)),
        contentPadding: const EdgeInsets.symmetric(horizontal: 10, vertical: 10),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final starred = _stock != null && _watchlist.contains(_stock!.symbol);

    return Scaffold(
      appBar: AppBar(
        titleSpacing: 12,
        title: const Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text('股票教材實戰 App', style: TextStyle(fontSize: 17, fontWeight: FontWeight.w700)),
            Text('全5單元：流動性・債券・泡沫・CAN SLIM & VCP',
                style: TextStyle(fontSize: 11, fontWeight: FontWeight.w400)),
          ],
        ),
        actions: [
          if (_stock != null)
            IconButton(
              tooltip: starred ? '移出自選股' : '加入自選股',
              onPressed: _toggleStarCurrent,
              icon: Icon(starred ? Icons.star_rounded : Icons.star_border_rounded,
                  color: starred ? Colors.amber : null),
            ),
          IconButton(
            tooltip: '切換深淺色',
            onPressed: widget.onToggleTheme,
            icon: Icon(widget.isDark ? Icons.light_mode_outlined : Icons.dark_mode_outlined),
          ),
        ],
      ),
      body: SafeArea(
        child: Column(
          children: [
            // Live Auto-Refresh Status Strip
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
              decoration: BoxDecoration(
                color: widget.isDark
                    ? const Color(0xFF131922)
                    : const Color(0xFFEAF0F6),
                border: Border(
                  bottom: BorderSide(
                    color: widget.isDark
                        ? Colors.white.withValues(alpha: 0.08)
                        : Colors.blueGrey.withValues(alpha: 0.14),
                  ),
                ),
              ),
              child: Row(
                children: [
                  Container(
                    width: 7,
                    height: 7,
                    decoration: BoxDecoration(
                      shape: BoxShape.circle,
                      color: _silentRefreshing
                          ? Colors.lightBlue
                          : (_autoRefresh
                              ? (widget.isDark ? Colors.tealAccent.shade400 : Colors.teal)
                              : Colors.grey),
                    ),
                  ),
                  const SizedBox(width: 6),
                  Expanded(
                    child: Text(
                      _silentRefreshing
                          ? '同步即時行情中... ${_fmtSyncClock(_lastSyncTime)}'
                          : '${_stock?.marketStateLabel.isNotEmpty == true ? _stock!.marketStateLabel : "⚡ 實時直連"} · ${_fmtSyncClock(_lastSyncTime)}',
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: TextStyle(
                        fontSize: 11,
                        fontWeight: FontWeight.w600,
                        color: Theme.of(context).colorScheme.onSurfaceVariant,
                      ),
                    ),
                  ),
                  const SizedBox(width: 6),
                  InkWell(
                    onTap: _toggleAutoRefresh,
                    borderRadius: BorderRadius.circular(999),
                    child: Container(
                      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                      decoration: BoxDecoration(
                        borderRadius: BorderRadius.circular(999),
                        color: _autoRefresh
                            ? Colors.teal.withValues(alpha: 0.18)
                            : Colors.blueGrey.withValues(alpha: 0.16),
                        border: Border.all(
                          color: _autoRefresh
                              ? Colors.teal.withValues(alpha: 0.55)
                              : Colors.blueGrey.withValues(alpha: 0.35),
                        ),
                      ),
                      child: Text(
                        _autoRefresh ? '⚡ 15秒:開' : '⏸ 15秒:關',
                        style: TextStyle(
                          fontSize: 10.5,
                          fontWeight: FontWeight.w700,
                          color: _autoRefresh
                              ? (widget.isDark ? Colors.tealAccent.shade400 : Colors.teal.shade700)
                              : null,
                        ),
                      ),
                    ),
                  ),
                  const SizedBox(width: 4),
                  InkWell(
                    onTap: _refreshLiveSilent,
                    borderRadius: BorderRadius.circular(999),
                    child: Container(
                      padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 3),
                      decoration: BoxDecoration(
                        borderRadius: BorderRadius.circular(999),
                        border: Border.all(
                          color: Colors.blueGrey.withValues(alpha: 0.35),
                        ),
                      ),
                      child: const Icon(Icons.refresh_rounded, size: 14),
                    ),
                  ),
                ],
              ),
            ),
            if (_loadingStock || _loadingWatchlist || _loadingMacro)
              const LinearProgressIndicator(minHeight: 2.5),
            Expanded(
              child: IndexedStack(
                index: _tabIndex,
                children: [
                  _buildStockTab(),
                  _buildBubbleTab(),
                  _buildWatchlistTab(),
                  _buildMacroTab(),
                  _buildCalculatorsTab(),
                ],
              ),
            ),
          ],
        ),
      ),
      bottomNavigationBar: NavigationBar(
        selectedIndex: _tabIndex,
        onDestinationSelected: (idx) {
          setState(() => _tabIndex = idx);
          if (idx == 2 && _watchlistResults.isEmpty && !_loadingWatchlist) {
            _scanWatchlist();
          } else if (idx == 3 && _macro == null && !_loadingMacro) {
            _loadMacro();
          }
        },
        height: 64,
        labelBehavior: NavigationDestinationLabelBehavior.alwaysShow,
        destinations: const [
          NavigationDestination(icon: Icon(Icons.candlestick_chart_outlined), selectedIcon: Icon(Icons.candlestick_chart), label: '個股診斷'),
          NavigationDestination(icon: Icon(Icons.bubble_chart_outlined), selectedIcon: Icon(Icons.bubble_chart), label: '泡沫排雷'),
          NavigationDestination(icon: Icon(Icons.star_border_rounded), selectedIcon: Icon(Icons.star_rounded), label: '自選雷達'),
          NavigationDestination(icon: Icon(Icons.public_outlined), selectedIcon: Icon(Icons.public), label: '總經債券'),
          NavigationDestination(icon: Icon(Icons.calculate_outlined), selectedIcon: Icon(Icons.calculate), label: '實戰計算'),
        ],
      ),
    );
  }

  /* ==================== TAB 1: SINGLE STOCK DIAGNOSIS ==================== */
  Widget _buildStockTab() {
    final d = _stock;
    return RefreshIndicator(
      onRefresh: () => _loadStock(_searchCtrl.text),
      child: ListView(
        padding: const EdgeInsets.fromLTRB(12, 10, 12, 24),
        children: [
          // Search Bar
          Row(
            children: [
              Expanded(
                child: TextField(
                  controller: _searchCtrl,
                  textInputAction: TextInputAction.search,
                  onSubmitted: _loadStock,
                  decoration: InputDecoration(
                    hintText: '輸入代號或中文：NVDA, 700, 騰訊, 2330, 台積電...',
                    hintStyle: const TextStyle(fontSize: 13),
                    prefixIcon: const Icon(Icons.search, size: 20),
                    isDense: true,
                    contentPadding: const EdgeInsets.symmetric(vertical: 10, horizontal: 12),
                    border: OutlineInputBorder(borderRadius: BorderRadius.circular(12)),
                  ),
                ),
              ),
              const SizedBox(width: 8),
              FilledButton(
                onPressed: () {
                  FocusScope.of(context).unfocus();
                  _loadStock(_searchCtrl.text);
                },
                style: FilledButton.styleFrom(
                  padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 11),
                  shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
                ),
                child: const Text('查詢', style: TextStyle(fontWeight: FontWeight.bold)),
              ),
            ],
          ),
          const SizedBox(height: 8),

          // Quick Preset Chips
          SizedBox(
            height: 34,
            child: ListView.separated(
              scrollDirection: Axis.horizontal,
              itemCount: _presets.length,
              separatorBuilder: (_, __) => const SizedBox(width: 6),
              itemBuilder: (ctx, idx) {
                final p = _presets[idx];
                final selected = d?.symbol == p['sym'];
                return ActionChip(
                  visualDensity: VisualDensity.compact,
                  backgroundColor: selected
                      ? Theme.of(context).colorScheme.primaryContainer
                      : null,
                  label: Text(p['lbl']!, style: const TextStyle(fontSize: 12)),
                  onPressed: () => _loadStock(p['sym']!),
                );
              },
            ),
          ),
          const SizedBox(height: 10),

          if (_stockError != null)
            Card(
              color: Colors.red.withValues(alpha: 0.14),
              child: Padding(
                padding: const EdgeInsets.all(12),
                child: Text(_stockError!, style: const TextStyle(color: Colors.redAccent)),
              ),
            ),

          if (d != null) ...[
            // Hero Card
            Card(
              child: Padding(
                padding: const EdgeInsets.all(14),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        Expanded(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Wrap(
                                spacing: 8,
                                crossAxisAlignment: WrapCrossAlignment.center,
                                children: [
                                  Text(d.symbol,
                                      style: const TextStyle(
                                          fontSize: 21,
                                          fontWeight: FontWeight.w800,
                                          fontFamily: 'monospace')),
                                  _pillBadge(d.marketLabel, Colors.blueGrey),
                                ],
                              ),
                              const SizedBox(height: 2),
                              Text('${d.name} · ${d.archetype}',
                                  style: TextStyle(
                                      fontSize: 12,
                                      color: Theme.of(context).colorScheme.onSurfaceVariant)),
                            ],
                          ),
                        ),
                        Column(
                          crossAxisAlignment: CrossAxisAlignment.end,
                          children: [
                            AnimatedContainer(
                              duration: const Duration(milliseconds: 350),
                              padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                              decoration: BoxDecoration(
                                borderRadius: BorderRadius.circular(6),
                                color: _flashDir == 1
                                    ? Colors.teal.withValues(alpha: 0.28)
                                    : (_flashDir == -1
                                        ? Colors.redAccent.withValues(alpha: 0.28)
                                        : Colors.transparent),
                              ),
                              child: Text('${d.currency} ${d.price}',
                                  style: const TextStyle(
                                      fontSize: 20,
                                      fontWeight: FontWeight.w800,
                                      fontFamily: 'monospace')),
                            ),
                            Text(
                              '${d.dayChangePct >= 0 ? "+" : ""}${d.dayChangePct.toStringAsFixed(2)}%',
                              style: TextStyle(
                                fontSize: 13,
                                fontWeight: FontWeight.w700,
                                fontFamily: 'monospace',
                                color: d.dayChangePct >= 0 ? Colors.teal : Colors.redAccent,
                              ),
                            ),
                            if (d.extPrice != null) ...[
                              const SizedBox(height: 3),
                              Container(
                                padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                                decoration: BoxDecoration(
                                  borderRadius: BorderRadius.circular(6),
                                  color: Colors.blueGrey.withValues(alpha: 0.16),
                                ),
                                child: Text(
                                  '${d.extLabel ?? "盤後"} ${d.extPrice!.toStringAsFixed(2)}'
                                  '${d.extChangePct != null ? " (${d.extChangePct! >= 0 ? "+" : ""}${d.extChangePct!.toStringAsFixed(2)}%)" : ""}',
                                  style: TextStyle(
                                    fontSize: 10.5,
                                    fontWeight: FontWeight.w600,
                                    fontFamily: 'monospace',
                                    color: (d.extChangePct ?? 0) >= 0 ? Colors.teal : Colors.redAccent,
                                  ),
                                ),
                              ),
                            ],
                          ],
                        ),
                      ],
                    ),
                    const SizedBox(height: 12),

                    // 3 KPI Boxes
                    Row(
                      children: [
                        Expanded(
                          child: _miniMetricBox(
                            '教材總評分',
                            '${d.courseScore} / 100',
                            d.courseScore >= 70
                                ? Colors.teal
                                : (d.courseScore >= 45 ? Colors.amber.shade700 : Colors.redAccent),
                          ),
                        ),
                        const SizedBox(width: 8),
                        Expanded(
                          child: _miniMetricBox(
                            'Weinstein 階段',
                            'Stage ${d.stageNum} (B#${d.baseCount})',
                            d.stageNum == 2
                                ? Colors.teal
                                : (d.stageNum == 4 ? Colors.redAccent : Colors.amber.shade700),
                          ),
                        ),
                        const SizedBox(width: 8),
                        Expanded(
                          child: _miniMetricBox(
                            '泡沫評分',
                            '${d.bubbleScore} / 38',
                            d.bubbleScore >= 17
                                ? Colors.redAccent
                                : (d.bubbleScore >= 9 ? Colors.amber.shade700 : Colors.teal),
                          ),
                        ),
                      ],
                    ),
                    const SizedBox(height: 10),

                    // Verdict Banner
                    Container(
                      width: double.infinity,
                      padding: const EdgeInsets.all(11),
                      decoration: BoxDecoration(
                        borderRadius: BorderRadius.circular(10),
                        color: _verdictColor(d.verdictLevel).withValues(alpha: 0.13),
                        border: Border.all(
                            color: _verdictColor(d.verdictLevel).withValues(alpha: 0.45)),
                      ),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(d.verdictTitle,
                              style: TextStyle(
                                  fontWeight: FontWeight.w700,
                                  fontSize: 13,
                                  color: _verdictColor(d.verdictLevel))),
                          const SizedBox(height: 3),
                          Text(d.verdictSummary, style: const TextStyle(fontSize: 12)),
                        ],
                      ),
                    ),
                  ],
                ),
              ),
            ),

            // Multi-Pane Touch Candlestick + MA + Mansfield RS Chart
            Card(
              child: Padding(
                padding: const EdgeInsets.all(12),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        const Text('K線 · 20/50/150/200MA · Darvas箱 · Mansfield RS',
                            style: TextStyle(fontSize: 12.5, fontWeight: FontWeight.w700)),
                        Text('RS ${d.ibdRs}',
                            style: const TextStyle(
                                fontSize: 12, fontWeight: FontWeight.bold, fontFamily: 'monospace')),
                      ],
                    ),
                    const SizedBox(height: 4),
                    Text(
                      _hoverBarIndex != null &&
                              _hoverBarIndex! >= 0 &&
                              _hoverBarIndex! < d.chartBars.length
                          ? () {
                              final b = d.chartBars[_hoverBarIndex!];
                              return '${b.date} | 收 ${b.close.toStringAsFixed(2)} | 50MA ${b.ma50?.toStringAsFixed(1) ?? "-"} | 200MA ${b.ma200?.toStringAsFixed(1) ?? "-"}';
                            }()
                          : '手指在圖上左右滑動可檢視每日價格與均線數值',
                      style: TextStyle(
                          fontSize: 11.5,
                          fontFamily: 'monospace',
                          color: Theme.of(context).colorScheme.onSurfaceVariant),
                    ),
                    const SizedBox(height: 6),
                    GestureDetector(
                      onHorizontalDragUpdate: (det) {
                        final box = context.findRenderObject() as RenderBox?;
                        final w = (box?.size.width ?? 340) - 48;
                        final idx = ((det.localPosition.dx / math.max(w, 1)) *
                                d.chartBars.length)
                            .floor()
                            .clamp(0, d.chartBars.length - 1);
                        setState(() => _hoverBarIndex = idx);
                      },
                      onTapDown: (det) {
                        final box = context.findRenderObject() as RenderBox?;
                        final w = (box?.size.width ?? 340) - 48;
                        final idx = ((det.localPosition.dx / math.max(w, 1)) *
                                d.chartBars.length)
                            .floor()
                            .clamp(0, d.chartBars.length - 1);
                        setState(() => _hoverBarIndex = idx);
                      },
                      child: SizedBox(
                        height: 270,
                        width: double.infinity,
                        child: CustomPaint(
                          painter: StockMultiPanePainter(
                            diagnosis: d,
                            isDark: widget.isDark,
                            hoverIndex: _hoverBarIndex,
                          ),
                        ),
                      ),
                    ),
                  ],
                ),
              ),
            ),

            // Trade Plan Card
            Card(
              child: Padding(
                padding: const EdgeInsets.all(14),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    const Text('實戰進出場價位 (Swing Rule 2A-B & O\'Neil 停損)',
                        style: TextStyle(fontSize: 13.5, fontWeight: FontWeight.bold)),
                    const SizedBox(height: 4),
                    Text('${d.primaryPattern} · ${d.buyZoneText}',
                        style: TextStyle(
                            fontSize: 12,
                            color: Theme.of(context).colorScheme.onSurfaceVariant)),
                    const SizedBox(height: 10),
                    GridView.count(
                      crossAxisCount: 2,
                      shrinkWrap: true,
                      physics: const NeverScrollableScrollPhysics(),
                      mainAxisSpacing: 8,
                      crossAxisSpacing: 8,
                      childAspectRatio: 2.35,
                      children: [
                        _kvTile('突破樞紐買點 Pivot', '${d.pivot}', '+5%上限: ${d.maxBuy5Pct}'),
                        _kvTile('整數偏移建議停損', '${d.recommendedStop}',
                            '風險 -${d.riskPct}% (8%線 ${d.oneil8PctStop})',
                            valColor: Colors.redAccent),
                        _kvTile('Swing 擺動目標 (2A-B)', '${d.swingTarget}',
                            '風報比 ${d.rrRatio} : 1 ${d.rrRatio >= 2 ? "✅" : "⚠️"}',
                            valColor: Colors.teal),
                        _kvTile('2R 半倉免費 / 3R 保本',
                            '${d.freeRoll2R} / ${d.breakeven3R}',
                            'Darvas [${d.darvasFloor}–${d.darvasCeiling}]'),
                      ],
                    ),
                  ],
                ),
              ),
            ),

            if (d.alerts.isNotEmpty)
              Card(
                child: Padding(
                  padding: const EdgeInsets.all(12),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: d.alerts
                        .map((a) => Padding(
                              padding: const EdgeInsets.symmetric(vertical: 3),
                              child: Text(a, style: const TextStyle(fontSize: 12.5)),
                            ))
                        .toList(),
                  ),
                ),
              ),

            // CAN SLIM Checklist
            Card(
              child: Padding(
                padding: const EdgeInsets.all(14),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        const Text('CAN SLIM + 階段核心檢核表',
                            style: TextStyle(fontSize: 13.5, fontWeight: FontWeight.bold)),
                        TextButton.icon(
                          onPressed: _openFundOverrideSheet,
                          icon: const Icon(Icons.edit_note, size: 16),
                          label: const Text('微調財報', style: TextStyle(fontSize: 12)),
                        ),
                      ],
                    ),
                    ...d.canslimChecks.map(_checkRow),
                  ],
                ),
              ),
            ),

            // Minervini 8-Point Template
            Card(
              child: Padding(
                padding: const EdgeInsets.all(14),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text('Minervini 8點第二階段趨勢模板 (${d.minerviniPassCount}/8 達標)',
                        style: const TextStyle(fontSize: 13.5, fontWeight: FontWeight.bold)),
                    const SizedBox(height: 6),
                    ...d.minerviniChecks.map(_checkRow),
                  ],
                ),
              ),
            ),
          ],
        ],
      ),
    );
  }

  /* ==================== TAB 2: BUBBLE & RISK ==================== */
  Widget _buildBubbleTab() {
    final d = _stock;
    if (d == null) {
      return const Center(child: Text('請先於「個股診斷」查詢股票'));
    }
    return ListView(
      padding: const EdgeInsets.all(12),
      children: [
        Card(
          child: Padding(
            padding: const EdgeInsets.all(14),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text('${d.symbol} 股票泡沫定量偵測儀 (教材 3.0 P.218–225)',
                    style: const TextStyle(fontSize: 14.5, fontWeight: FontWeight.bold)),
                const SizedBox(height: 10),
                Row(
                  children: [
                    Expanded(
                      child: _miniMetricBox(
                        '泡沫總分',
                        '${d.bubbleScore} / 38',
                        d.bubbleScore >= 17 ? Colors.redAccent : Colors.teal,
                      ),
                    ),
                    const SizedBox(width: 8),
                    Expanded(
                      flex: 2,
                      child: _miniMetricBox('五階段定位', '${d.bubbleBand}\n${d.bubbleStage}',
                          Colors.blueGrey),
                    ),
                  ],
                ),
                const SizedBox(height: 12),
                const Text('#17 敘事主導度 (0=基本面, 1=故事題材, 2=這次不一樣狂熱)',
                    style: TextStyle(fontSize: 12)),
                const SizedBox(height: 4),
                SegmentedButton<int>(
                  segments: const [
                    ButtonSegment(value: 0, label: Text('0分')),
                    ButtonSegment(value: 1, label: Text('1分 題材')),
                    ButtonSegment(value: 2, label: Text('2分 狂熱')),
                  ],
                  selected: {_narrativePts},
                  onSelectionChanged: (s) {
                    setState(() => _narrativePts = s.first);
                    _loadStock(d.symbol);
                  },
                ),
                const SizedBox(height: 10),
                const Text('#18 散戶/期權擁擠度 (0=正常, 1=主題擁擠, 2=末日期權狂熱)',
                    style: TextStyle(fontSize: 12)),
                const SizedBox(height: 4),
                SegmentedButton<int>(
                  segments: const [
                    ButtonSegment(value: 0, label: Text('0分')),
                    ButtonSegment(value: 1, label: Text('1分 擁擠')),
                    ButtonSegment(value: 2, label: Text('2分 期權狂熱')),
                  ],
                  selected: {_retailPts},
                  onSelectionChanged: (s) {
                    setState(() => _retailPts = s.first);
                    _loadStock(d.symbol);
                  },
                ),
              ],
            ),
          ),
        ),
        Card(
          child: Padding(
            padding: const EdgeInsets.all(14),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text('泡沫過熱與回撤分項指標',
                    style: TextStyle(fontSize: 13.5, fontWeight: FontWeight.bold)),
                const SizedBox(height: 6),
                ...d.bubbleItems.map((it) => _checkRow(CheckItem(
                      code: it.code,
                      title: it.title,
                      value: it.value,
                      rule: it.rule,
                      passed: !it.passed, // Green when NOT flashing bubble warning
                    ))),
              ],
            ),
          ),
        ),
      ],
    );
  }

  /* ==================== TAB 3: WATCHLIST RADAR ==================== */
  Widget _buildWatchlistTab() {
    final addCtrl = TextEditingController();
    return RefreshIndicator(
      onRefresh: _scanWatchlist,
      child: ListView(
        padding: const EdgeInsets.all(12),
        children: [
          Row(
            children: [
              Expanded(
                child: TextField(
                  controller: addCtrl,
                  decoration: InputDecoration(
                    hintText: '新增自選股代號或中文 (如 3690.HK, 美團)',
                    hintStyle: const TextStyle(fontSize: 12.5),
                    isDense: true,
                    contentPadding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
                    border: OutlineInputBorder(borderRadius: BorderRadius.circular(10)),
                  ),
                ),
              ),
              const SizedBox(width: 8),
              FilledButton.tonal(
                onPressed: () async {
                  final raw = addCtrl.text.trim();
                  if (raw.isEmpty) return;
                  final sym = await CourseEngine.resolveSymbol(raw);
                  if (!_watchlist.contains(sym)) {
                    setState(() => _watchlist.insert(0, sym));
                  }
                  _scanWatchlist();
                },
                child: const Text('新增掃描'),
              ),
            ],
          ),
          const SizedBox(height: 10),
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Text('自選股橫向評分排行 (${_watchlist.length} 檔)',
                  style: const TextStyle(fontSize: 13.5, fontWeight: FontWeight.bold)),
              TextButton.icon(
                onPressed: _scanWatchlist,
                icon: const Icon(Icons.refresh, size: 16),
                label: const Text('即時重掃', style: TextStyle(fontSize: 12)),
              ),
            ],
          ),
          if (_watchlistResults.isEmpty && !_loadingWatchlist)
            const Padding(
              padding: EdgeInsets.all(24),
              child: Center(child: Text('點擊「即時重掃」載入全部自選股最新評分')),
            ),
          ..._watchlistResults.map((r) => Card(
                child: InkWell(
                  borderRadius: BorderRadius.circular(14),
                  onTap: () {
                    setState(() {
                      _stock = r;
                      _searchCtrl.text = r.symbol;
                      _tabIndex = 0;
                    });
                  },
                  child: Padding(
                    padding: const EdgeInsets.all(12),
                    child: Row(
                      children: [
                        Container(
                          width: 44,
                          height: 44,
                          alignment: Alignment.center,
                          decoration: BoxDecoration(
                            borderRadius: BorderRadius.circular(10),
                            color: (r.courseScore >= 70
                                    ? Colors.teal
                                    : (r.courseScore >= 45 ? Colors.amber : Colors.redAccent))
                                .withValues(alpha: 0.16),
                          ),
                          child: Text('${r.courseScore}',
                              style: const TextStyle(
                                  fontWeight: FontWeight.w800,
                                  fontSize: 16,
                                  fontFamily: 'monospace')),
                        ),
                        const SizedBox(width: 10),
                        Expanded(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text('${r.symbol} · ${r.name}',
                                  maxLines: 1,
                                  overflow: TextOverflow.ellipsis,
                                  style: const TextStyle(
                                      fontWeight: FontWeight.bold, fontSize: 13.5)),
                              const SizedBox(height: 2),
                              Text(
                                'Stage ${r.stageNum} · 模板 ${r.minerviniPassCount}/8 · RS ${r.ibdRs} · 樞紐 ${r.pivot}',
                                style: TextStyle(
                                    fontSize: 11.5,
                                    fontFamily: 'monospace',
                                    color: Theme.of(context).colorScheme.onSurfaceVariant),
                              ),
                            ],
                          ),
                        ),
                        Column(
                          crossAxisAlignment: CrossAxisAlignment.end,
                          children: [
                            Text('${r.currency} ${r.price}',
                                style: const TextStyle(
                                    fontWeight: FontWeight.bold,
                                    fontSize: 13,
                                    fontFamily: 'monospace')),
                            Text(
                              '${r.dayChangePct >= 0 ? "+" : ""}${r.dayChangePct.toStringAsFixed(2)}%',
                              style: TextStyle(
                                  fontSize: 11.5,
                                  fontFamily: 'monospace',
                                  color: r.dayChangePct >= 0 ? Colors.teal : Colors.redAccent),
                            ),
                          ],
                        ),
                      ],
                    ),
                  ),
                ),
              )),
        ],
      ),
    );
  }

  /* ==================== TAB 4: MACRO LIQUIDITY & BONDS ==================== */
  Widget _buildMacroTab() {
    final m = _macro;
    return RefreshIndicator(
      onRefresh: _loadMacro,
      child: ListView(
        padding: const EdgeInsets.all(12),
        children: [
          if (m == null)
            const Padding(
              padding: EdgeInsets.all(32),
              child: Center(child: Text('載入 NY Fed 與美國財政部即時流動性數據中...')),
            )
          else ...[
            Card(
              child: Padding(
                padding: const EdgeInsets.all(14),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        const Text('美股 7分制流動性 (S&P / Nasdaq)',
                            style: TextStyle(fontSize: 14, fontWeight: FontWeight.bold)),
                        _pillBadge('${m.usScore}/7 · 淨 \$${m.netFedLiqT ?? "--"}T',
                            m.usScore >= 4 ? Colors.teal : Colors.amber.shade700),
                      ],
                    ),
                    const SizedBox(height: 4),
                    Text(m.usBand, style: const TextStyle(fontSize: 12.5, fontWeight: FontWeight.w600)),
                    const SizedBox(height: 6),
                    ...m.usItems.map(_checkRow),
                  ],
                ),
              ),
            ),
            Card(
              child: Padding(
                padding: const EdgeInsets.all(14),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        const Text('港陸股 11分制流動性 (HSI / CSI300)',
                            style: TextStyle(fontSize: 14, fontWeight: FontWeight.bold)),
                        _pillBadge('${m.cnScore}/11 · 差 ${m.cnSpread}%', Colors.teal),
                      ],
                    ),
                    const SizedBox(height: 4),
                    Text(m.cnBand, style: const TextStyle(fontSize: 12.5, fontWeight: FontWeight.w600)),
                    const SizedBox(height: 6),
                    ...m.cnItems.map(_checkRow),
                  ],
                ),
              ),
            ),
            Card(
              child: Padding(
                padding: const EdgeInsets.all(14),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      '美債殖利率與緊急降息四儀表 (10Y-3M: ${m.spread10y3m ?? "--"}%)',
                      style: const TextStyle(fontSize: 13.5, fontWeight: FontWeight.bold),
                    ),
                    const SizedBox(height: 8),
                    ...m.emergencyDials.map(_checkRow),
                  ],
                ),
              ),
            ),
            Card(
              child: Padding(
                padding: const EdgeInsets.all(14),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      '11大板塊 40/30/20/10 輪動 (${m.crashKillSwitch ? "🚨觸發崩盤Kill-Switch" : m.activeCycleZh})',
                      style: const TextStyle(fontSize: 13.5, fontWeight: FontWeight.bold),
                    ),
                    const SizedBox(height: 8),
                    ...m.sectorRankings.asMap().entries.map((e) {
                      final idx = e.key + 1;
                      final row = e.value;
                      final rs = row['rs1m'] as double;
                      return Padding(
                        padding: const EdgeInsets.symmetric(vertical: 5),
                        child: Row(
                          mainAxisAlignment: MainAxisAlignment.spaceBetween,
                          children: [
                            Text('#$idx ${row['zh']}', style: const TextStyle(fontSize: 12.5)),
                            Text(
                              '1M RS ${rs >= 0 ? "+" : ""}$rs% · ${row['score']}分',
                              style: TextStyle(
                                  fontSize: 12,
                                  fontFamily: 'monospace',
                                  fontWeight: FontWeight.w600,
                                  color: rs >= 0 ? Colors.teal : Colors.redAccent),
                            ),
                          ],
                        ),
                      );
                    }),
                  ],
                ),
              ),
            ),
          ],
        ],
      ),
    );
  }

  /* ==================== TAB 5: CALCULATORS ==================== */
  Widget _buildCalculatorsTab() {
    // 1. Offline Custom Stock Math
    final cp = double.tryParse(_cPriceCtrl.text) ?? 0;
    final cpiv = double.tryParse(_cPivCtrl.text) ?? 1;
    final clow = double.tryParse(_cLowCtrl.text) ?? 0;
    final c50 = double.tryParse(_cMa50Ctrl.text) ?? 0;
    final c200 = double.tryParse(_cMa200Ctrl.text) ?? 0;
    final cMaxBuy = double.parse((cpiv * 1.05).toStringAsFixed(2));
    final cStructStop = CourseEngine.roundStopOffset(clow);
    final cOneilStop = CourseEngine.roundStopOffset(cpiv * 0.92);
    final cStructRisk = (1 - cStructStop / math.max(cpiv, 0.01)) * 100;
    final cRecStop = (cStructRisk >= 1.5 && cStructRisk <= 8.0) ? cStructStop : cOneilStop;
    final cRiskPct = ((1 - cRecStop / math.max(cpiv, 0.01)) * 100).toStringAsFixed(1);
    final cSwingTgt = double.parse((2 * cpiv - math.max(clow, cpiv * 0.68)).toStringAsFixed(2));
    final cStage = (cp > c50 && c50 > c200)
        ? 'Stage 2 多頭排列 ✅'
        : ((cp < c50 && c50 < c200) ? 'Stage 4 空頭嚴禁買入 ⚠️' : 'Stage 1/3 整理期');

    // 2. Pyramiding Math
    final s1 = double.tryParse(_pS1Ctrl.text) ?? 0;
    final p1 = double.tryParse(_pP1Ctrl.text) ?? 0;
    final l1 = double.tryParse(_pL1Ctrl.text) ?? 0;
    final s2 = double.tryParse(_pS2Ctrl.text) ?? 0;
    final p2 = double.tryParse(_pP2Ctrl.text) ?? 0;
    final totSh = math.max(1.0, s1 + s2);
    final r0 = s1 * math.max(0.0, p1 - l1);
    final sameRiskStop = (s1 * p1 + s2 * p2 - r0) / totSh;
    final zeroRiskStop = (s1 * p1 + s2 * p2) / totSh;

    // 3. Wealth & ETF Drag Math
    final wExp = double.tryParse(_wExpCtrl.text) ?? 0;
    final wCur = double.tryParse(_wCurCtrl.text) ?? 0;
    final wPmt = double.tryParse(_wPmtCtrl.text) ?? 0;
    final wYrs = (int.tryParse(_wYrsCtrl.text) ?? 20).clamp(1, 50);
    final target25x = wExp * 12 * 25;
    double comp(double drag) {
      var b = wCur;
      final mr = (0.095 - drag) / 12.0;
      for (var m = 0; m < wYrs * 12; m++) {
        b = b * (1.0 + mr) + wPmt;
      }
      return b;
    }

    return ListView(
      padding: const EdgeInsets.all(12),
      children: [
        // Offline Any-Stock Quick Calculator
        Card(
          child: Padding(
            padding: const EdgeInsets.all(14),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text('1. 出街離線自訂股票即計器 (Weinstein & O\'Neil)',
                    style: TextStyle(fontSize: 14, fontWeight: FontWeight.bold)),
                const SizedBox(height: 10),
                Row(children: [
                  Expanded(child: _numField('代號/名稱', _cSymCtrl, onChanged: () => setState(() {}))),
                  const SizedBox(width: 8),
                  Expanded(child: _numField('現價', _cPriceCtrl, onChanged: () => setState(() {}))),
                ]),
                const SizedBox(height: 8),
                Row(children: [
                  Expanded(child: _numField('樞紐高點 A', _cPivCtrl, onChanged: () => setState(() {}))),
                  const SizedBox(width: 8),
                  Expanded(child: _numField('回檔低點 B', _cLowCtrl, onChanged: () => setState(() {}))),
                ]),
                const SizedBox(height: 8),
                Row(children: [
                  Expanded(child: _numField('50MA', _cMa50Ctrl, onChanged: () => setState(() {}))),
                  const SizedBox(width: 8),
                  Expanded(child: _numField('200MA', _cMa200Ctrl, onChanged: () => setState(() {}))),
                ]),
                const SizedBox(height: 10),
                Text('判定：$cStage · 標準買區 $cpiv ~ $cMaxBuy',
                    style: const TextStyle(fontSize: 12.5, fontWeight: FontWeight.bold)),
                const SizedBox(height: 4),
                Text('建議整數偏移停損：$cRecStop (-$cRiskPct%)  |  Swing目標價 (2A-B)：$cSwingTgt',
                    style: const TextStyle(fontSize: 12.5, fontFamily: 'monospace')),
              ],
            ),
          ),
        ),

        // Minervini Pyramiding
        Card(
          child: Padding(
            padding: const EdgeInsets.all(14),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text('2. Minervini 金字塔加碼「零本金風險」計算機 (P.293)',
                    style: TextStyle(fontSize: 14, fontWeight: FontWeight.bold)),
                const SizedBox(height: 10),
                Row(children: [
                  Expanded(child: _numField('首筆股數 S1', _pS1Ctrl, onChanged: () => setState(() {}))),
                  const SizedBox(width: 8),
                  Expanded(child: _numField('首筆買價 P1', _pP1Ctrl, onChanged: () => setState(() {}))),
                  const SizedBox(width: 8),
                  Expanded(child: _numField('首筆停損 L1', _pL1Ctrl, onChanged: () => setState(() {}))),
                ]),
                const SizedBox(height: 8),
                Row(children: [
                  Expanded(child: _numField('加碼股數 S2', _pS2Ctrl, onChanged: () => setState(() {}))),
                  const SizedBox(width: 8),
                  Expanded(child: _numField('加碼買價 P2', _pP2Ctrl, onChanged: () => setState(() {}))),
                ]),
                const SizedBox(height: 10),
                Text(
                  '維持原風險 (\$${r0.toStringAsFixed(0)}) 全倉停損：\$${sameRiskStop.toStringAsFixed(2)}\n零本金風險全倉保本停損 (均價)：\$${zeroRiskStop.toStringAsFixed(2)}',
                  style: const TextStyle(fontSize: 12.5, fontFamily: 'monospace', height: 1.5),
                ),
              ],
            ),
          ),
        ),

        // Financial Freedom & ETF Drag
        Card(
          child: Padding(
            padding: const EdgeInsets.all(14),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text('3. 財務自由 25倍法則 & S&P 500 ETF 股息稅損耗',
                    style: TextStyle(fontSize: 14, fontWeight: FontWeight.bold)),
                const SizedBox(height: 10),
                Row(children: [
                  Expanded(child: _numField('每月開支 (\$)', _wExpCtrl, onChanged: () => setState(() {}))),
                  const SizedBox(width: 8),
                  Expanded(child: _numField('現有本金 (\$)', _wCurCtrl, onChanged: () => setState(() {}))),
                ]),
                const SizedBox(height: 8),
                Row(children: [
                  Expanded(child: _numField('每月定投 (\$)', _wPmtCtrl, onChanged: () => setState(() {}))),
                  const SizedBox(width: 8),
                  Expanded(child: _numField('年期 (年)', _wYrsCtrl, onChanged: () => setState(() {}))),
                ]),
                const SizedBox(height: 10),
                Text(
                  '財務自由目標 (年開支×25)：\$${target25x.round()}\n'
                  '• 美股 VOO (30%股息稅)：\$${comp(0.0044).round()}\n'
                  '• 愛爾蘭 CSPX.L (15%股息稅)：\$${comp(0.0027).round()}\n'
                  '• 愛爾蘭合成 SPXS.L (0%股息稅)：\$${comp(0.0010).round()}',
                  style: const TextStyle(fontSize: 12.5, fontFamily: 'monospace', height: 1.55),
                ),
              ],
            ),
          ),
        ),
      ],
    );
  }

  Color _verdictColor(String lvl) {
    switch (lvl) {
      case 'bullish':
        return Colors.teal;
      case 'bearish':
        return Colors.redAccent;
      default:
        return Colors.amber.shade700;
    }
  }

  Widget _pillBadge(String text, Color col) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
      decoration: BoxDecoration(
        borderRadius: BorderRadius.circular(6),
        color: col.withValues(alpha: 0.16),
      ),
      child: Text(text,
          style: TextStyle(fontSize: 11.5, fontWeight: FontWeight.w700, color: col)),
    );
  }

  Widget _miniMetricBox(String label, String val, Color col) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
      decoration: BoxDecoration(
        borderRadius: BorderRadius.circular(10),
        color: Theme.of(context).colorScheme.surfaceContainerHighest.withValues(alpha: 0.45),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(label,
              style: TextStyle(
                  fontSize: 11, color: Theme.of(context).colorScheme.onSurfaceVariant)),
          const SizedBox(height: 2),
          Text(val,
              style: TextStyle(
                  fontSize: 13.5,
                  fontWeight: FontWeight.w800,
                  fontFamily: 'monospace',
                  color: col)),
        ],
      ),
    );
  }

  Widget _kvTile(String label, String val, String sub, {Color? valColor}) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 7),
      decoration: BoxDecoration(
        borderRadius: BorderRadius.circular(10),
        color: Theme.of(context).colorScheme.surfaceContainerHighest.withValues(alpha: 0.4),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          Text(label,
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
              style: TextStyle(
                  fontSize: 11, color: Theme.of(context).colorScheme.onSurfaceVariant)),
          Text(val,
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
              style: TextStyle(
                  fontSize: 14,
                  fontWeight: FontWeight.w800,
                  fontFamily: 'monospace',
                  color: valColor)),
          Text(sub,
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
              style: TextStyle(
                  fontSize: 10.5, color: Theme.of(context).colorScheme.onSurfaceVariant)),
        ],
      ),
    );
  }

  Widget _checkRow(CheckItem c) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 6),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(
            c.passed ? Icons.check_circle_rounded : Icons.error_outline_rounded,
            size: 18,
            color: c.passed ? Colors.teal : Colors.amber.shade700,
          ),
          const SizedBox(width: 8),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text('${c.code} · ${c.title}',
                    style: const TextStyle(fontSize: 12.5, fontWeight: FontWeight.w700)),
                Text(c.value,
                    style: const TextStyle(fontSize: 12, fontFamily: 'monospace')),
                Text(c.rule,
                    style: TextStyle(
                        fontSize: 11,
                        color: Theme.of(context).colorScheme.onSurfaceVariant)),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

/* ==================== CUSTOM PAINTER: CANDLES + MAS + DARVAS + MANSFIELD RS ==================== */
class StockMultiPanePainter extends CustomPainter {
  final StockDiagnosis diagnosis;
  final bool isDark;
  final int? hoverIndex;

  StockMultiPanePainter({
    required this.diagnosis,
    required this.isDark,
    this.hoverIndex,
  });

  @override
  void paint(Canvas canvas, Size size) {
    final bars = diagnosis.chartBars;
    if (bars.isEmpty) return;

    final gridPaint = Paint()
      ..color = isDark ? Colors.white.withValues(alpha: 0.09) : Colors.black.withValues(alpha: 0.07)
      ..strokeWidth = 1;
    final textCol = isDark ? const Color(0xFF94A3B8) : const Color(0xFF475569);
    const upCol = Color(0xFF10B981);
    const dnCol = Color(0xFFF43F5E);

    const padL = 4.0;
    const padR = 46.0;
    final plotW = math.max(10.0, size.width - padL - padR);

    const pTop = 8.0, pBot = 166.0, pH = pBot - pTop;
    const vTop = 176.0, vBot = 212.0, vH = vBot - vTop;
    const rTop = 222.0, rBot = 264.0, rH = rBot - rTop;

    var minP = bars.first.low;
    var maxP = bars.first.high;
    var maxV = 1.0;
    for (final b in bars) {
      minP = math.min(minP, math.min(b.low, b.ma200 ?? b.low));
      maxP = math.max(maxP, math.max(b.high, b.ma200 ?? b.high));
      if (b.volume > maxV) maxV = b.volume;
    }
    if (diagnosis.pivot <= maxP * 1.15) maxP = math.max(maxP, diagnosis.pivot * 1.02);
    if (diagnosis.recommendedStop >= minP * 0.85) {
      minP = math.min(minP, diagnosis.recommendedStop * 0.98);
    }
    final pSpan = math.max(maxP - minP, 0.01);
    double yPrice(double v) => pBot - ((v - minP) / pSpan) * pH;
    final stepX = plotW / bars.length;
    double xBar(int i) => padL + (i + 0.5) * stepX;

    for (var g = 0; g <= 3; g++) {
      final py = pTop + (pH * g) / 3;
      canvas.drawLine(Offset(padL, py), Offset(padL + plotW, py), gridPaint);
      final pv = maxP - (pSpan * g) / 3;
      final tp = TextPainter(
        text: TextSpan(
          text: pv.toStringAsFixed(pv < 15 ? 2 : 0),
          style: TextStyle(color: textCol, fontSize: 10, fontFamily: 'monospace'),
        ),
        textDirection: TextDirection.ltr,
      )..layout();
      tp.paint(canvas, Offset(padL + plotW + 4, py - 5));
    }

    // Darvas Box rectangle on last 30 bars
    final dStart = math.max(0, bars.length - 30);
    final rect = Rect.fromLTRB(
      padL + dStart * stepX,
      yPrice(diagnosis.darvasCeiling),
      padL + plotW,
      yPrice(diagnosis.darvasFloor),
    );
    canvas.drawRect(
        rect, Paint()..color = const Color(0xFF38BDF8).withValues(alpha: 0.09));
    canvas.drawRect(
        rect,
        Paint()
          ..color = const Color(0xFF38BDF8).withValues(alpha: 0.35)
          ..style = PaintingStyle.stroke);

    // Pivot & Stop horizontal lines
    void drawLevel(double val, Color col) {
      if (val < minP || val > maxP) return;
      final y = yPrice(val);
      final p = Paint()
        ..color = col
        ..strokeWidth = 1.1;
      for (double x = padL; x < padL + plotW; x += 8) {
        canvas.drawLine(Offset(x, y), Offset(math.min(x + 4, padL + plotW), y), p);
      }
    }

    drawLevel(diagnosis.pivot, const Color(0xFF14B8A6));
    drawLevel(diagnosis.recommendedStop, const Color(0xFFF43F5E));

    // Candlesticks + Volume
    final bodyW = (stepX * 0.65).clamp(1.5, 6.0);
    for (var i = 0; i < bars.length; i++) {
      final b = bars[i];
      final cx = xBar(i);
      final isUp = b.close >= b.open;
      final col = isUp ? upCol : dnCol;
      canvas.drawLine(
        Offset(cx, yPrice(b.high)),
        Offset(cx, yPrice(b.low)),
        Paint()
          ..color = col
          ..strokeWidth = 1,
      );
      final yO = yPrice(b.open);
      final yC = yPrice(b.close);
      canvas.drawRect(
        Rect.fromLTWH(
          cx - bodyW / 2,
          math.min(yO, yC),
          bodyW,
          math.max(1.5, (yC - yO).abs()),
        ),
        Paint()..color = col,
      );

      final vh = (b.volume / maxV) * vH;
      canvas.drawRect(
        Rect.fromLTWH(cx - bodyW / 2, vBot - vh, bodyW, vh),
        Paint()..color = col.withValues(alpha: 0.45),
      );
    }

    // MAs
    void drawMa(double? Function(DailyBar) getter, Color col, double w) {
      final path = Path();
      var started = false;
      for (var i = 0; i < bars.length; i++) {
        final v = getter(bars[i]);
        if (v == null) continue;
        final pt = Offset(xBar(i), yPrice(v));
        if (!started) {
          path.moveTo(pt.dx, pt.dy);
          started = true;
        } else {
          path.lineTo(pt.dx, pt.dy);
        }
      }
      if (started) {
        canvas.drawPath(
            path,
            Paint()
              ..color = col
              ..strokeWidth = w
              ..style = PaintingStyle.stroke);
      }
    }

    drawMa((b) => b.ma20, const Color(0xFF0EA5E9), 1.2);
    drawMa((b) => b.ma50, const Color(0xFFF59E0B), 1.5);
    drawMa((b) => b.ma150, const Color(0xFFA855F7), 1.3);
    drawMa((b) => b.ma200, const Color(0xFFEF4444), 1.6);

    // Mansfield RS Pane
    final mans = diagnosis.mansfieldSeries;
    canvas.drawRect(Rect.fromLTWH(padL, rTop, plotW, rH), gridPaint..style = PaintingStyle.stroke);
    if (mans.length >= 3) {
      var maxAbs = 8.0;
      for (final m in mans) {
        if (m.abs() > maxAbs) maxAbs = m.abs();
      }
      final yZero = rTop + rH / 2;
      canvas.drawLine(Offset(padL, yZero), Offset(padL + plotW, yZero), gridPaint);
      final rsPath = Path();
      for (var i = 0; i < mans.length; i++) {
        final mx = padL + (i / (mans.length - 1)) * plotW;
        final my = yZero - (mans[i] / maxAbs) * (rH * 0.43);
        if (i == 0) {
          rsPath.moveTo(mx, my);
        } else {
          rsPath.lineTo(mx, my);
        }
      }
      canvas.drawPath(
        rsPath,
        Paint()
          ..color = diagnosis.mansfieldRs >= 0 ? upCol : dnCol
          ..strokeWidth = 1.6
          ..style = PaintingStyle.stroke,
      );
    }

    if (hoverIndex != null && hoverIndex! >= 0 && hoverIndex! < bars.length) {
      final hx = xBar(hoverIndex!);
      canvas.drawLine(
        Offset(hx, pTop),
        Offset(hx, rBot),
        Paint()
          ..color = textCol.withValues(alpha: 0.5)
          ..strokeWidth = 1,
      );
    }
  }

  @override
  bool shouldRepaint(covariant StockMultiPanePainter oldDelegate) {
    return oldDelegate.diagnosis != diagnosis ||
        oldDelegate.isDark != isDark ||
        oldDelegate.hoverIndex != hoverIndex;
  }
}
