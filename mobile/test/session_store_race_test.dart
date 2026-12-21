import 'dart:async';

import 'package:flutter_test/flutter_test.dart';
import 'package:hamdanesh/core/auth/secure_key_value.dart';
import 'package:hamdanesh/core/auth/secure_token_store.dart';
import 'package:hamdanesh/core/auth/token_store.dart';

/// ذخیرهٔ ساختگی با کنترل قطعی: نوشتن اول تا آزادشدن [gate] معلق می‌ماند (بدون sleep).
/// سقف انتظار نقطهٔ هماهنگی (شکست قابل‌تشخیص به‌جای گیر کردن).
const waitLimit = Duration(seconds: 5);

class GatedKv implements SecureKeyValue {
  final Map<String, String> data = {};
  Completer<void>? gate;
  bool _gateUsed = false;
  final Completer<void> firstWriteStarted = Completer<void>();

  @override
  Future<String?> read(String k) async => data[k];

  @override
  Future<void> write(String k, String v) async {
    if (gate != null && !_gateUsed) {
      _gateUsed = true;
      firstWriteStarted.complete();
      await gate!.future;
    }
    data[k] = v;
  }

  @override
  Future<void> delete(String k) async {
    data.remove(k);
  }
}

void main() {
  test('logout (clear) during an in-flight save: session is NOT revived', () async {
    final kv = GatedKv()..gate = Completer<void>();
    final s = await SecureTokenStore.create(kv);

    final saving = s.save(access: 'A-late', refresh: 'R-late');
    final savingResult = expectLater(saving, throwsA(isA<SessionSupersededException>()));
    await kv.firstWriteStarted.future.timeout(waitLimit); // save در میانهٔ نوشتن است
    final clearing = s.clear(); // logout هم‌زمان
    kv.gate!.complete();

    await savingResult;
    await clearing;
    expect(s.accessToken, isNull);
    expect(s.refreshToken, isNull);
    expect(kv.data, isEmpty); // هیچ توکنی در ذخیرهٔ امن نمانده
    expect((await SecureTokenStore.create(kv)).refreshToken, isNull);
  });

  test('save that completes before logout is wiped by clear', () async {
    final kv = GatedKv();
    final s = await SecureTokenStore.create(kv);
    await s.save(access: 'A1', refresh: 'R1');
    await s.clear();
    expect(s.accessToken, isNull);
    expect(kv.data, isEmpty);
  });

  test('new login after logout is not wiped by the older superseded save', () async {
    final kv = GatedKv()..gate = Completer<void>();
    final s = await SecureTokenStore.create(kv);

    final oldSave = s.save(access: 'A-old', refresh: 'R-old');
    final oldResult = expectLater(oldSave, throwsA(isA<SessionSupersededException>()));
    await kv.firstWriteStarted.future.timeout(waitLimit);
    final clearing = s.clear();
    final newSave = s.save(access: 'A-new', refresh: 'R-new'); // ورود دوباره
    kv.gate!.complete();

    await oldResult;
    await clearing;
    await newSave;
    expect(s.accessToken, 'A-new');
    expect(s.refreshToken, 'R-new');
    expect(kv.data[SecureTokenStore.accessKey], 'A-new');
    expect(kv.data[SecureTokenStore.refreshKey], 'R-new');
  });

  test('save requested after clear started but queued behind it still persists', () async {
    final kv = GatedKv();
    final s = await SecureTokenStore.create(kv);
    await s.save(access: 'A1', refresh: 'R1');
    final clearing = s.clear();
    final saving = s.save(access: 'A2', refresh: 'R2');
    await clearing;
    await saving;
    expect(s.accessToken, 'A2');
    expect(kv.data[SecureTokenStore.refreshKey], 'R2');
  });
}
