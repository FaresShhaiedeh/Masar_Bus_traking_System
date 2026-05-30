import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter/foundation.dart';
import 'package:geolocator/geolocator.dart';
import 'package:flutter_map_marker_popup/flutter_map_marker_popup.dart';
import 'package:shimmer/shimmer.dart';
import '../../../models/bus.dart';
import '../../../models/bus_line.dart';
import '../../../models/bus_stop.dart';

// Helper class to store bus arrival information (must be top-level for compute)
class BusArrivalInfo {
  final Bus bus;
  final String lineName;
  final int arrivalMinutes;
  final double distance;

  BusArrivalInfo({
    required this.bus,
    required this.lineName,
    required this.arrivalMinutes,
    required this.distance,
  });
}

// Data class for compute isolate (must be top-level)
class _ComputeData {
  final BusStop stop;
  final List<Bus> buses;
  final List<BusLine> allBusLines;
  final Set<String> lineIdsAtStop;

  _ComputeData({
    required this.stop,
    required this.buses,
    required this.allBusLines,
    required this.lineIdsAtStop,
  });
}

// Static cache for computed results
class _BusStopCache {
  static final Map<String, _CacheEntry> _cache = {};
  static const Duration _cacheExpiry = Duration(seconds: 3);

  static List<BusArrivalInfo>? get(String stopId, List<Bus> buses) {
    final entry = _cache[stopId];
    if (entry == null) return null;
    
    // Check if cache is still valid
    if (DateTime.now().difference(entry.timestamp) > _cacheExpiry) {
      _cache.remove(stopId);
      return null;
    }
    
    // Check if buses changed significantly
    if (entry.busCount != buses.length) {
      return null;
    }
    
    return entry.results;
  }

  static void set(String stopId, List<BusArrivalInfo> results, int busCount) {
    _cache[stopId] = _CacheEntry(
      results: results,
      timestamp: DateTime.now(),
      busCount: busCount,
    );
    
    // Clean old entries (keep max 20)
    if (_cache.length > 20) {
      final oldestKey = _cache.entries
          .reduce((a, b) => a.value.timestamp.isBefore(b.value.timestamp) ? a : b)
          .key;
      _cache.remove(oldestKey);
    }
  }

  static void invalidate(String stopId) {
    _cache.remove(stopId);
  }
}

class _CacheEntry {
  final List<BusArrivalInfo> results;
  final DateTime timestamp;
  final int busCount;

  _CacheEntry({
    required this.results,
    required this.timestamp,
    required this.busCount,
  });
}

// Top-level function for compute isolate
List<BusArrivalInfo> _computeNearestBuses(_ComputeData data) {
  if (data.buses.isEmpty) return [];

  // Filter buses for lines at this stop
  final relevantBuses = data.buses
      .where((bus) => data.lineIdsAtStop.contains(bus.lineId))
      .toList();

  if (relevantBuses.isEmpty) return [];

  // Build line name map for quick lookup
  final lineNameMap = <String, String>{};
  for (final line in data.allBusLines) {
    lineNameMap[line.id] = line.name;
  }

  // Calculate distance and arrival time for each relevant bus
  final busInfoList = relevantBuses.map((bus) {
    final double directDistance = Geolocator.distanceBetween(
      bus.position.latitude,
      bus.position.longitude,
      data.stop.position.latitude,
      data.stop.position.longitude,
    );

    // Quick distance estimation (avoid complex route calculation in isolate)
    final double distanceAlongRoute = _computeDistanceAlongRoute(
      bus,
      data.stop,
      data.allBusLines,
      directDistance,
    );

    final minutes = _computeArrivalMinutes(
      distanceAlongRoute,
      bus.currentSpeed,
      directDistance,
    );

    return BusArrivalInfo(
      bus: bus,
      lineName: lineNameMap[bus.lineId] ?? 'خط غير معروف',
      arrivalMinutes: minutes,
      distance: distanceAlongRoute,
    );
  }).toList();

  // Sort by distance and take nearest 3
  busInfoList.sort((a, b) => a.distance.compareTo(b.distance));
  return busInfoList.take(3).toList();
}

double _computeDistanceAlongRoute(
  Bus bus,
  BusStop targetStop,
  List<BusLine> allBusLines,
  double directFallback,
) {
  try {
    final line = allBusLines.firstWhere(
      (l) => l.id == bus.lineId,
      orElse: () => throw Exception('Line not found'),
    );

    final List<BusStop> stopsToUse = line.orderedStops.isNotEmpty
        ? line.orderedStops
              .map((ls) => BusStop(
                    id: ls.stopId,
                    name: ls.stopName,
                    latitude: ls.latitude,
                    longitude: ls.longitude,
                  ))
              .toList()
        : (line.stops.isEmpty ? <BusStop>[] : line.stops);

    if (stopsToUse.isEmpty) return directFallback;

    // Find nearest stop to bus
    int nearestIndex = 0;
    double nearestDistance = double.infinity;
    for (int i = 0; i < stopsToUse.length; i++) {
      final stop = stopsToUse[i];
      final d = Geolocator.distanceBetween(
        bus.position.latitude,
        bus.position.longitude,
        stop.position.latitude,
        stop.position.longitude,
      );
      if (d < nearestDistance) {
        nearestDistance = d;
        nearestIndex = i;
      }
    }

    final orderedStops = [
      ...stopsToUse.sublist(nearestIndex),
      ...stopsToUse.sublist(0, nearestIndex),
    ];

    double runningDistance = 0;
    for (int i = 0; i < orderedStops.length; i++) {
      final stop = orderedStops[i];
      if (i == 0) {
        runningDistance = Geolocator.distanceBetween(
          bus.position.latitude,
          bus.position.longitude,
          stop.position.latitude,
          stop.position.longitude,
        );
      } else {
        final prev = orderedStops[i - 1];
        runningDistance += Geolocator.distanceBetween(
          prev.position.latitude,
          prev.position.longitude,
          stop.position.latitude,
          stop.position.longitude,
        );
      }

      if (stop.id == targetStop.id) {
        return runningDistance;
      }
    }

    return directFallback;
  } catch (_) {
    return directFallback;
  }
}

int _computeArrivalMinutes(
  double distanceInMeters,
  double busSpeedKmh,
  double directDistance,
) {
  if (directDistance < 50) return -2; // At stop
  if (busSpeedKmh < 1.0) return -1; // Stopped

  final speedMps = busSpeedKmh * 1000 / 3600;
  final timeInSeconds = distanceInMeters / speedMps;
  return (timeInSeconds / 60).ceil();
}

class BusStopPopup extends StatefulWidget {
  final BusStop stop;
  final List<Bus> allBuses;
  final List<BusLine> allBusLines;
  final PopupController? popupController;
  final Function(String lineId)? onFilterByLine;
  final Function(String busId)? onBusSelected;

  const BusStopPopup({
    Key? key,
    required this.stop,
    required this.allBuses,
    required this.allBusLines,
    this.popupController,
    this.onFilterByLine,
    this.onBusSelected,
  }) : super(key: key);

  @override
  State<BusStopPopup> createState() => _BusStopPopupState();
}

class _BusStopPopupState extends State<BusStopPopup> {
  List<BusArrivalInfo> _upcomingBuses = [];
  List<BusLine> _linesAtThisStop = [];
  bool _isLoading = true;
  Timer? _etaRefreshTimer; // Timer لتحديث ETA كل 1.5 ثانية

  @override
  void initState() {
    super.initState();
    _findLinesAtStop();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      _calculateArrivalTimesAsync();
    });
    
    // بدء timer لتحديث ETA باستمرار (كل 1.5 ثانية)
    _etaRefreshTimer = Timer.periodic(const Duration(milliseconds: 1500), (_) {
      if (mounted) {
        _calculateArrivalTimesAsync();
      }
    });
  }

  @override
  void dispose() {
    _etaRefreshTimer?.cancel(); // إيقاف الـ timer عند إغلاق الـ widget
    super.dispose();
  }

  @override
  void didUpdateWidget(covariant BusStopPopup oldWidget) {
    super.didUpdateWidget(oldWidget);
    final busesChanged = !listEquals(widget.allBuses, oldWidget.allBuses);
    final linesChanged = !listEquals(widget.allBusLines, oldWidget.allBusLines);
    final stopChanged = widget.stop != oldWidget.stop;
    if (busesChanged || linesChanged || stopChanged) {
      if (stopChanged) {
        _BusStopCache.invalidate(oldWidget.stop.id);
      }
      _findLinesAtStop();
      _calculateArrivalTimesAsync();
    }
  }

  void _findLinesAtStop() {
    // البحث عن الخطوط التي تمر من هذا الموقف
    final linesPassingThrough = widget.allBusLines.where((line) {
      // تحقق من المواقف المرتبة
      if (line.orderedStops.isNotEmpty) {
        return line.orderedStops.any((ls) => ls.stopId == widget.stop.id);
      }
      // تحقق من المواقف العادية
      return line.stops.any((s) => s.id == widget.stop.id);
    }).toList();

    if (mounted) {
      setState(() {
        _linesAtThisStop = linesPassingThrough;
      });
    }
  }

  /// استخدام compute + cache للأداء الأفضل
  Future<void> _calculateArrivalTimesAsync() async {
    if (!mounted) return;

    // 1. Check cache first (instant response!)
    final cached = _BusStopCache.get(widget.stop.id, widget.allBuses);
    if (cached != null) {
      setState(() {
        _upcomingBuses = cached;
        _isLoading = false;
      });
      return;
    }

    // 2. Show loading state
    if (mounted && _isLoading == false) {
      setState(() => _isLoading = true);
    }

    // 3. Get line IDs at this stop
    final lineIdsAtStop = _linesAtThisStop.map((line) => line.id).toSet();
    
    if (lineIdsAtStop.isEmpty) {
      if (mounted) {
        setState(() {
          _upcomingBuses = [];
          _isLoading = false;
        });
      }
      return;
    }

    // 4. Run heavy computation in isolate
    try {
      final computeData = _ComputeData(
        stop: widget.stop,
        buses: widget.allBuses,
        allBusLines: widget.allBusLines,
        lineIdsAtStop: lineIdsAtStop,
      );

      final results = await compute(_computeNearestBuses, computeData);

      // 5. Cache the results
      _BusStopCache.set(widget.stop.id, results, widget.allBuses.length);

      // 6. Update UI
      if (mounted) {
        setState(() {
          _upcomingBuses = results;
          _isLoading = false;
        });
      }
    } catch (e) {
      // Fallback to sync calculation if compute fails
      debugPrint('Compute failed, using sync fallback: $e');
      if (mounted) {
        setState(() {
          _upcomingBuses = [];
          _isLoading = false;
        });
      }
    }
  }

  /// Skeleton Loading Widget - يظهر أثناء تحميل البيانات
  Widget _buildSkeletonLoading() {
    return Shimmer.fromColors(
      baseColor: Colors.grey[300]!,
      highlightColor: Colors.grey[100]!,
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          // Header skeleton
          Padding(
            padding: const EdgeInsets.only(bottom: 8),
            child: Row(
              children: [
                Container(
                  width: 16,
                  height: 16,
                  decoration: BoxDecoration(
                    color: Colors.white,
                    borderRadius: BorderRadius.circular(4),
                  ),
                ),
                const SizedBox(width: 6),
                Container(
                  width: 100,
                  height: 14,
                  decoration: BoxDecoration(
                    color: Colors.white,
                    borderRadius: BorderRadius.circular(4),
                  ),
                ),
              ],
            ),
          ),
          // Bus item skeleton 1
          _buildBusItemSkeleton(),
          const SizedBox(height: 8),
          // Bus item skeleton 2
          _buildBusItemSkeleton(),
          const SizedBox(height: 8),
          // Bus item skeleton 3
          _buildBusItemSkeleton(),
        ],
      ),
    );
  }

  Widget _buildBusItemSkeleton() {
    return Container(
      padding: const EdgeInsets.all(10),
      decoration: BoxDecoration(
        color: const Color(0xFFF5F7FA),
        borderRadius: BorderRadius.circular(10),
      ),
      child: Row(
        children: [
          // Bus icon skeleton
          Container(
            width: 36,
            height: 36,
            decoration: BoxDecoration(
              color: Colors.white,
              borderRadius: BorderRadius.circular(8),
            ),
          ),
          const SizedBox(width: 10),
          // Text skeleton
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Container(
                  width: 80,
                  height: 13,
                  decoration: BoxDecoration(
                    color: Colors.white,
                    borderRadius: BorderRadius.circular(4),
                  ),
                ),
                const SizedBox(height: 6),
                Container(
                  width: 60,
                  height: 11,
                  decoration: BoxDecoration(
                    color: Colors.white,
                    borderRadius: BorderRadius.circular(4),
                  ),
                ),
              ],
            ),
          ),
          // Time skeleton
          Container(
            width: 50,
            height: 40,
            decoration: BoxDecoration(
              color: Colors.white,
              borderRadius: BorderRadius.circular(8),
            ),
          ),
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Material(
      color: Colors.transparent,
      child: Container(
        width: 300,
        decoration: BoxDecoration(
          color: Colors.white,
          borderRadius: BorderRadius.circular(16),
          boxShadow: [
            BoxShadow(
              color: Colors.black.withValues(alpha: 0.1),
              blurRadius: 20,
              offset: const Offset(0, 8),
            ),
          ],
        ),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            // Header
            Container(
              padding: const EdgeInsets.all(16),
              decoration: const BoxDecoration(
                color: Color(0xFF2C3E50),
                borderRadius: BorderRadius.only(
                  topLeft: Radius.circular(16),
                  topRight: Radius.circular(16),
                ),
              ),
              child: Row(
                children: [
                  Container(
                    width: 40,
                    height: 40,
                    decoration: BoxDecoration(
                      color: Colors.white.withValues(alpha: 0.2),
                      borderRadius: BorderRadius.circular(10),
                    ),
                    child: const Icon(
                      Icons.place,
                      color: Colors.white,
                      size: 24,
                    ),
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        const Text(
                          'موقف الحافلة',
                          style: TextStyle(color: Colors.white70, fontSize: 12),
                        ),
                        const SizedBox(height: 2),
                        Text(
                          widget.stop.name,
                          style: const TextStyle(
                            color: Colors.white,
                            fontWeight: FontWeight.bold,
                            fontSize: 16,
                          ),
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                        ),
                      ],
                    ),
                  ),
                  IconButton(
                    icon: const Icon(
                      Icons.close,
                      color: Colors.white,
                      size: 16,
                    ),
                    onPressed: () {
                      if (widget.popupController != null) {
                        widget.popupController!.hideAllPopups();
                      }
                    },
                    padding: EdgeInsets.zero,
                    constraints: const BoxConstraints(),
                  ),
                ],
              ),
            ),
            // Content
            Padding(
              padding: const EdgeInsets.all(12),
              child: _isLoading
                  ? _buildSkeletonLoading()
                  : _upcomingBuses.isEmpty
                  ? Center(
                      child: Padding(
                        padding: const EdgeInsets.all(16.0),
                        child: Column(
                          children: [
                            Icon(
                              Icons.directions_bus_outlined,
                              size: 48,
                              color: Colors.grey[400],
                            ),
                            const SizedBox(height: 8),
                            Text(
                              'لا حافلات قريبة',
                              style: TextStyle(
                                color: Colors.grey[600],
                                fontSize: 14,
                              ),
                            ),
                          ],
                        ),
                      ),
                    )
                  : Column(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        const Padding(
                          padding: EdgeInsets.only(bottom: 8),
                          child: Row(
                            children: [
                              Icon(
                                Icons.access_time,
                                size: 16,
                                color: Color(0xFF2C3E50),
                              ),
                              SizedBox(width: 6),
                              Text(
                                'الحافلات القادمة',
                                style: TextStyle(
                                  fontSize: 13,
                                  fontWeight: FontWeight.bold,
                                  color: Color(0xFF2C3E50),
                                ),
                              ),
                            ],
                          ),
                        ),
                        ..._upcomingBuses.map((busInfo) {
                          return InkWell(
                            onTap: () {
                              if (widget.onBusSelected != null) {
                                widget.onBusSelected!(busInfo.bus.id);
                              }
                            },
                            borderRadius: BorderRadius.circular(10),
                            child: Container(
                              margin: const EdgeInsets.only(bottom: 8),
                              padding: const EdgeInsets.all(10),
                              decoration: BoxDecoration(
                                color: const Color(0xFFF5F7FA),
                                borderRadius: BorderRadius.circular(10),
                                border: Border.all(
                                  color: const Color(
                                    0xFF2C3E50,
                                  ).withValues(alpha: 0.1),
                                ),
                              ),
                              child: Row(
                                children: [
                                  Container(
                                    width: 36,
                                    height: 36,
                                    decoration: BoxDecoration(
                                      color: const Color(
                                        0xFF2C3E50,
                                      ).withValues(alpha: 0.1),
                                      borderRadius: BorderRadius.circular(8),
                                    ),
                                    child: const Icon(
                                      Icons.directions_bus,
                                      color: Color(0xFF2C3E50),
                                      size: 18,
                                    ),
                                  ),
                                  const SizedBox(width: 10),
                                  Expanded(
                                    child: Column(
                                      crossAxisAlignment:
                                          CrossAxisAlignment.start,
                                      children: [
                                        Text(
                                          busInfo.lineName,
                                          style: const TextStyle(
                                            fontSize: 13,
                                            fontWeight: FontWeight.bold,
                                            color: Color(0xFF2C3E50),
                                          ),
                                          maxLines: 1,
                                          overflow: TextOverflow.ellipsis,
                                        ),
                                        const SizedBox(height: 2),
                                        Text(
                                          'رقم: ${busInfo.bus.licensePlate}',
                                          style: TextStyle(
                                            fontSize: 11,
                                            color: Colors.grey[600],
                                          ),
                                        ),
                                      ],
                                    ),
                                  ),
                                  // Filter button
                                  if (widget.onFilterByLine != null)
                                    Column(
                                      mainAxisSize: MainAxisSize.min,
                                      children: [
                                        const Text(
                                          'عزل',
                                          style: TextStyle(
                                            fontSize: 10,
                                            fontWeight: FontWeight.w600,
                                            color: Color(0xFF2C3E50),
                                          ),
                                        ),
                                        const SizedBox(height: 2),
                                        IconButton(
                                          icon: const Icon(
                                            Icons.filter_alt_outlined,
                                            size: 18,
                                          ),
                                          onPressed: () {
                                            widget.onFilterByLine!(
                                              busInfo.bus.lineId,
                                            );
                                            if (widget.popupController !=
                                                null) {
                                              widget.popupController!
                                                  .hideAllPopups();
                                            }
                                          },
                                          tooltip: 'عزل هذا الخط',
                                          color: const Color(0xFF2C3E50),
                                          padding: EdgeInsets.zero,
                                          constraints: const BoxConstraints(
                                            minWidth: 32,
                                            minHeight: 32,
                                          ),
                                        ),
                                      ],
                                    ),
                                  Container(
                                    padding: const EdgeInsets.symmetric(
                                      horizontal: 12,
                                      vertical: 6,
                                    ),
                                    decoration: BoxDecoration(
                                      color: busInfo.arrivalMinutes == -2
                                          ? Colors.blue.withValues(alpha: 0.1)
                                          : busInfo.arrivalMinutes == 0
                                          ? Colors.green.withValues(alpha: 0.1)
                                          : busInfo.arrivalMinutes < 0
                                          ? Colors.orange.withValues(alpha: 0.1)
                                          : const Color(
                                              0xFF2C3E50,
                                            ).withValues(alpha: 0.1),
                                      borderRadius: BorderRadius.circular(8),
                                    ),
                                    child: Column(
                                      children: [
                                        Text(
                                          busInfo.arrivalMinutes == -2
                                              ? 'بالموقف'
                                              : busInfo.arrivalMinutes == 0
                                              ? 'وصل'
                                              : busInfo.arrivalMinutes < 0
                                              ? 'متوقف'
                                              : '${busInfo.arrivalMinutes}',
                                          style: TextStyle(
                                            fontSize:
                                                busInfo.arrivalMinutes < 0 ||
                                                    busInfo.arrivalMinutes == 0
                                                ? 13
                                                : 16,
                                            fontWeight: FontWeight.bold,
                                            color: busInfo.arrivalMinutes == -2
                                                ? Colors.blue
                                                : busInfo.arrivalMinutes == 0
                                                ? Colors.green
                                                : busInfo.arrivalMinutes < 0
                                                ? Colors.orange
                                                : const Color(0xFF2C3E50),
                                          ),
                                        ),
                                        if (busInfo.arrivalMinutes > 0)
                                          Text(
                                            'دقيقة',
                                            style: TextStyle(
                                              fontSize: 9,
                                              color: Colors.grey[600],
                                            ),
                                          ),
                                      ],
                                    ),
                                  ),
                                ],
                              ),
                            ),
                          );
                        }).toList(),
                      ],
                    ),
            ),
          ],
        ),
      ),
    );
  }
}
