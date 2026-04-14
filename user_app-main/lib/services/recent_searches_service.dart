import 'package:hive_flutter/hive_flutter.dart';

/// خدمة حفظ عمليات البحث الأخيرة
class RecentSearchesService {
  static const String _boxName = 'recent_searches';
  static const int _maxSearches = 10;
  
  static Box<String>? _box;
  
  /// تهيئة الخدمة
  static Future<void> init() async {
    if (!Hive.isBoxOpen(_boxName)) {
      _box = await Hive.openBox<String>(_boxName);
    } else {
      _box = Hive.box<String>(_boxName);
    }
  }
  
  /// إضافة بحث جديد
  static Future<void> addSearch(String query) async {
    if (query.trim().isEmpty) return;
    
    await init();
    
    final searches = getSearches();
    
    // إزالة البحث إذا كان موجوداً (لتحريكه للأعلى)
    searches.remove(query.trim());
    
    // إضافة البحث الجديد في البداية
    searches.insert(0, query.trim());
    
    // الاحتفاظ بآخر 10 عمليات بحث فقط
    if (searches.length > _maxSearches) {
      searches.removeRange(_maxSearches, searches.length);
    }
    
    // حفظ القائمة
    await _box?.clear();
    for (int i = 0; i < searches.length; i++) {
      await _box?.put(i.toString(), searches[i]);
    }
  }
  
  /// الحصول على عمليات البحث الأخيرة
  static List<String> getSearches() {
    if (_box == null || !_box!.isOpen) return [];
    
    final searches = <String>[];
    for (int i = 0; i < _maxSearches; i++) {
      final search = _box?.get(i.toString());
      if (search != null) {
        searches.add(search);
      }
    }
    return searches;
  }
  
  /// حذف بحث معين
  static Future<void> removeSearch(String query) async {
    await init();
    
    final searches = getSearches();
    searches.remove(query);
    
    await _box?.clear();
    for (int i = 0; i < searches.length; i++) {
      await _box?.put(i.toString(), searches[i]);
    }
  }
  
  /// مسح كل عمليات البحث
  static Future<void> clearAll() async {
    await init();
    await _box?.clear();
  }
}
