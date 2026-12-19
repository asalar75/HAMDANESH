import 'package:flutter/material.dart';

/// تم موقت (OQ-BRAND باز است: هویت بصری و فونت نهایی تعیین نشده). فونت سیستم؛ بدون سرویس ثالث (PERF-25).
ThemeData buildTheme(Brightness b) => ThemeData(
      useMaterial3: true,
      colorScheme: ColorScheme.fromSeed(seedColor: const Color(0xFF2A6F97), brightness: b),
    );
