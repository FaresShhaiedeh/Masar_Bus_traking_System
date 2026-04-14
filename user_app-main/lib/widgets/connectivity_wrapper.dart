import 'package:flutter/material.dart';
import 'package:connectivity_plus/connectivity_plus.dart';
import 'dart:async';

class ConnectivityWrapper extends StatefulWidget {
  final Widget child;
  final Widget Function(VoidCallback onRetry) noInternetScreen;

  const ConnectivityWrapper({
    super.key,
    required this.child,
    required this.noInternetScreen,
  });

  @override
  State<ConnectivityWrapper> createState() => _ConnectivityWrapperState();
}

class _ConnectivityWrapperState extends State<ConnectivityWrapper> {
  late StreamSubscription<List<ConnectivityResult>> _connectivitySubscription;
  bool _hasConnection = true;
  bool _isChecking = true;

  @override
  void initState() {
    super.initState();
    _checkInitialConnection();
    _listenToConnectivityChanges();
  }

  Future<void> _checkInitialConnection() async {
    final connectivityResult = await Connectivity().checkConnectivity();
    setState(() {
      _hasConnection = !connectivityResult.contains(ConnectivityResult.none);
      _isChecking = false;
    });
  }

  void _listenToConnectivityChanges() {
    _connectivitySubscription = Connectivity().onConnectivityChanged.listen(
      (List<ConnectivityResult> results) {
        final hasConnection = !results.contains(ConnectivityResult.none);
        if (_hasConnection != hasConnection) {
          setState(() {
            _hasConnection = hasConnection;
          });
        }
      },
    );
  }

  Future<void> _retry() async {
    setState(() {
      _isChecking = true;
    });
    
    await Future.delayed(const Duration(milliseconds: 500));
    await _checkInitialConnection();
  }

  @override
  void dispose() {
    _connectivitySubscription.cancel();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    if (_isChecking) {
      return const Scaffold(
        body: Center(
          child: CircularProgressIndicator(),
        ),
      );
    }

    if (!_hasConnection) {
      return widget.noInternetScreen(_retry);
    }

    return widget.child;
  }
}
