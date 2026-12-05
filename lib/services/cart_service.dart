import 'package:flutter/foundation.dart';
import '../models/product_model.dart';

class CartItem {
  final ProductModel product;
  double quantity;

  CartItem({
    required this.product,
    this.quantity = 1,
  });

  double get total {
    return product.price * quantity;
  }

  Map<String, dynamic> toCartMap() {
    return {
      'productId': product.id,
      'name': product.name,
      'category': product.category,
      'price': product.price,
      'negotiatedPrice': 0.0,
      'quantity': quantity,
      'availableQuantity': product.quantity,
      'unit': product.unit,
      'farmerId': product.farmerId,
      'farmerName': product.farmerName,
      'farmerLocation': product.location,
      'imageUrl': product.image,
    };
  }
}

class CartService {
  CartService._privateConstructor();

  static final CartService instance =
      CartService._privateConstructor();

  final List<CartItem> _items = [];
  final ValueNotifier<int> versionNotifier = ValueNotifier<int>(0);

  void _notify() {
    versionNotifier.value++;
  }

  // ============================================================
  // GET ITEMS
  // ============================================================

  List<CartItem> get items {
    return List.unmodifiable(_items);
  }

  // ============================================================
  // CART COUNT
  // ============================================================

  int get itemCount {
    return _items.length;
  }

  // ============================================================
  // TOTAL WEIGHT
  // ============================================================

  double get totalQuantity {
    double total = 0;

    for (final item in _items) {
      total += item.quantity;
    }

    return total;
  }

  // ============================================================
  // SUBTOTAL
  // ============================================================

  double get subtotal {
    double total = 0;

    for (final item in _items) {
      total += item.total;
    }

    return total;
  }

  // ============================================================
  // ADD PRODUCT
  // ============================================================

  void addProduct(ProductModel product) {
    final existingIndex = _items.indexWhere(
      (item) => item.product.id == product.id,
    );

    if (existingIndex != -1) {
      _items[existingIndex].quantity += 1;
    } else {
      _items.add(
        CartItem(
          product: product,
          quantity: 1,
        ),
      );
    }
    _notify();
  }

  // ============================================================
  // INCREASE
  // ============================================================

  void increase(CartItem item) {
    final index = _items.indexOf(item);

    if (index == -1) return;

    // Do not exceed available stock.
    if (_items[index].quantity <
        _items[index].product.quantity) {
      _items[index].quantity += 1;
      _notify();
    }
  }

  void increaseByProductId(String productId) {
    final idx = _items.indexWhere((i) => i.product.id == productId);
    if (idx != -1) {
      increase(_items[idx]);
    }
  }

  // ============================================================
  // DECREASE
  // ============================================================

  void decrease(CartItem item) {
    final index = _items.indexOf(item);

    if (index == -1) return;

    if (_items[index].quantity > 1) {
      _items[index].quantity -= 1;
      _notify();
    }
  }

  void decreaseByProductId(String productId) {
    final idx = _items.indexWhere((i) => i.product.id == productId);
    if (idx != -1) {
      if (_items[idx].quantity > 1) {
        decrease(_items[idx]);
      } else {
        remove(_items[idx]);
      }
    }
  }

  // ============================================================
  // REMOVE
  // ============================================================

  void remove(CartItem item) {
    _items.remove(item);
    _notify();
  }

  void removeByProductId(String productId) {
    _items.removeWhere((i) => i.product.id == productId);
    _notify();
  }

  // ============================================================
  // CLEAR
  // ============================================================

  void clear() {
    _items.clear();
    _notify();
  }

  List<Map<String, dynamic>> asCartItemMaps() {
    return _items.map((e) => e.toCartMap()).toList();
  }

  List<Map<String, dynamic>> toBackendCheckoutItems() {
    return _items.map((e) {
      return <String, dynamic>{
        'listing_id': e.product.id,
        'farmer_id': e.product.farmerId.isNotEmpty ? e.product.farmerId : 'farmer_seed_01',
        'crop_id': e.product.name,
        'quantity': e.quantity,
        'unit_price': e.product.price,
        'unit': e.product.unit,
      };
    }).toList();
  }

  // ============================================================
  // CHECK PRODUCT EXISTS
  // ============================================================

  bool contains(ProductModel product) {
    return _items.any(
      (item) => item.product.id == product.id,
    );
  }
}