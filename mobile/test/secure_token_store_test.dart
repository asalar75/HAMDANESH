import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:hamdanesh/core/auth/secure_key_value.dart';
import 'package:hamdanesh/core/auth/secure_token_store.dart';

class FakeKv implements SecureKeyValue {
  final Map<String, String> data = {};
  bool failRead = false;
  bool failWrite = false;
  bool failDelete = false;
  @override
  Future<String?> read(String k) async {
    if (failRead) throw Exception('unwrap key failed');
    return data[k];
  }

  @override
  Future<void> write(String k, String v) async {
    if (failWrite) throw Exception('write failed');
    data[k] = v;
  }

  @override
  Future<void> delete(String k) async {
    if (failDelete) throw Exception('delete failed');
    data.remove(k);
  }
}

void main() {
  test('save then restart (new instance) restores session', () async {
    final kv = FakeKv();
    final a = await SecureTokenStore.create(kv);
    expect(a.accessToken, isNull);
    await a.save(access: 'A1', refresh: 'R1');
    final b = await SecureTokenStore.create(kv); // شبیه‌سازی kill/restart
    expect(b.accessToken, 'A1');
    expect(b.refreshToken, 'R1');
  });

  test('clear (logout) removes memory and secure storage', () async {
    final kv = FakeKv();
    final s = await SecureTokenStore.create(kv);
    await s.save(access: 'A1', refresh: 'R1');
    await s.clear();
    expect(s.accessToken, isNull);
    expect(kv.data, isEmpty);
    expect((await SecureTokenStore.create(kv)).refreshToken, isNull);
  });

  test('clear still drops in-memory tokens if native delete fails', () async {
    final kv = FakeKv();
    final s = await SecureTokenStore.create(kv);
    await s.save(access: 'A1', refresh: 'R1');
    kv.failDelete = true;
    await expectLater(s.clear(), throwsException);
    expect(s.accessToken, isNull);
    expect(s.refreshToken, isNull);
  });

  test('rotation: refresh replaces both tokens', () async {
    final kv = FakeKv();
    final s = await SecureTokenStore.create(kv);
    await s.save(access: 'A1', refresh: 'R1');
    await s.save(access: 'A2', refresh: 'R2');
    expect(kv.data[SecureTokenStore.refreshKey], 'R2');
    expect(s.accessToken, 'A2');
  });

  test('failed write leaves no half-written session and rethrows', () async {
    final kv = FakeKv();
    final s = await SecureTokenStore.create(kv);
    await s.save(access: 'A1', refresh: 'R1');
    kv.failWrite = true;
    await expectLater(s.save(access: 'A2', refresh: 'R2'), throwsException);
    expect(s.accessToken, isNull);
    expect(s.refreshToken, isNull);
  });

  test('read failure (e.g. invalid Keystore key after restore) => signed out + wiped', () async {
    final kv = FakeKv();
    kv.data[SecureTokenStore.accessKey] = 'A1';
    kv.data[SecureTokenStore.refreshKey] = 'R1';
    kv.failRead = true;
    final s = await SecureTokenStore.create(kv);
    expect(s.accessToken, isNull);
    expect(kv.data, isEmpty);
  });

  test('incomplete pair is treated as invalid and wiped', () async {
    final kv = FakeKv();
    kv.data[SecureTokenStore.accessKey] = 'A1';
    final s = await SecureTokenStore.create(kv);
    expect(s.accessToken, isNull);
    expect(kv.data, isEmpty);
  });

  test('toString never contains token values', () async {
    final s = await SecureTokenStore.create(FakeKv());
    await s.save(access: 'SECRET-A', refresh: 'SECRET-R');
    expect(s.toString().contains('SECRET'), isFalse);
  });

  test('static: lib never stores tokens in insecure storage or logs them', () {
    final files = Directory('lib')
        .listSync(recursive: true)
        .whereType<File>()
        .where((f) => f.path.endsWith('.dart'));
    for (final f in files) {
      // کامنت‌ها نادیده گرفته می‌شوند؛ فقط کد بررسی می‌شود.
      final src = f
          .readAsLinesSync()
          .where((l) => !l.trimLeft().startsWith('//'))
          .join('\n');
      expect(src.contains('shared_preferences'), isFalse, reason: f.path);
      expect(src.contains('SharedPreferences'), isFalse, reason: f.path);
      expect(RegExp(r'\b(print|debugPrint)\(').hasMatch(src), isFalse, reason: f.path);
      expect(RegExp(r'(File|writeAsString|writeAsBytes)\(').hasMatch(src), isFalse, reason: f.path);
    }
  });
}
