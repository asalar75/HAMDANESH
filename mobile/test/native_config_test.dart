import 'dart:io';

import 'package:flutter_test/flutter_test.dart';

/// Static checks of the committed native projects (M2.7 native scaffold, P-30).
/// These do not replace device/simulator validation (NOT RUN).
void main() {
  const appId = 'ir.hamdanesh.app';
  String read(String path) => File(path).readAsStringSync();

  group('Android', () {
    final gradle = read('android/app/build.gradle.kts');
    final manifest = read('android/app/src/main/AndroidManifest.xml');

    test('applicationId and namespace are the approved identifier', () {
      expect(gradle, contains('applicationId = "$appId"'));
      expect(gradle, contains('namespace = "$appId"'));
    });

    test('minSdk >= 24 and compileSdk >= 37 are explicit', () {
      final min = RegExp(r'minSdk\s*=\s*(\d+)').firstMatch(gradle);
      final compile = RegExp(r'compileSdk\s*=\s*(\d+)').firstMatch(gradle);
      expect(min, isNotNull);
      expect(compile, isNotNull);
      expect(int.parse(min!.group(1)!), greaterThanOrEqualTo(24));
      expect(int.parse(compile!.group(1)!), greaterThanOrEqualTo(37));
    });

    test('Gradle wrapper pins an official distribution checksum', () {
      final props = read('android/gradle/wrapper/gradle-wrapper.properties');
      expect(props, contains('gradle-8.14-all.zip'));
      expect(
          props,
          contains('distributionSha256Sum='
              'efe9a3d147d948d7528a9887fa35abcf24ca1a43ad06439996490f77569b02d1'));
    });

    test('main manifest declares INTERNET outside <application>', () {
      const permission =
          '<uses-permission android:name="android.permission.INTERNET"/>';
      expect(manifest, contains(permission));
      expect(manifest.indexOf(permission),
          lessThan(manifest.indexOf('<application')));
    });

    test('backup is disabled and rules are referenced', () {
      expect(manifest, contains('android:allowBackup="false"'));
      expect(manifest, contains('android:fullBackupContent="@xml/backup_rules"'));
      expect(manifest,
          contains('android:dataExtractionRules="@xml/data_extraction_rules"'));
    });

    test('secure-storage preference files are excluded everywhere', () {
      final backup = read('android/app/src/main/res/xml/backup_rules.xml');
      final extraction =
          read('android/app/src/main/res/xml/data_extraction_rules.xml');
      for (final file in ['FlutterSecureStorage.xml', 'FlutterSecureKeyStorage.xml']) {
        final exclude = 'exclude domain="sharedpref" path="$file"';
        expect(backup, contains(exclude));
        // cloud-backup and device-transfer: once in each section.
        expect(RegExp(RegExp.escape(exclude)).allMatches(extraction).length, 2);
      }
    });
  });

  group('iOS', () {
    final pbxproj = read('ios/Runner.xcodeproj/project.pbxproj');

    test('every app PRODUCT_BUNDLE_IDENTIFIER is the approved identifier', () {
      final ids = RegExp(r'PRODUCT_BUNDLE_IDENTIFIER = ([^;]+);')
          .allMatches(pbxproj)
          .map((m) => m.group(1)!)
          .toList();
      expect(ids, isNotEmpty);
      for (final id in ids) {
        expect(id == appId || id == '$appId.RunnerTests', isTrue, reason: id);
      }
      expect(ids.where((id) => id == appId).length, 3); // Debug, Release, Profile
    });

    test('Flutter generated plugin Swift package is wired into the Xcode project', () {
      expect(pbxproj, contains('FlutterGeneratedPluginSwiftPackage'));
      expect(pbxproj, contains('XCLocalSwiftPackageReference'));
      expect(pbxproj, contains('XCSwiftPackageProductDependency'));
    });

    test('Info.plist declares the approved locales (P-16: fa, en)', () {
      final plist = read('ios/Runner/Info.plist');
      final block = RegExp(
              r'<key>CFBundleLocalizations</key>\s*<array>(.*?)</array>',
              dotAll: true)
          .firstMatch(plist);
      expect(block, isNotNull);
      final locales = RegExp(r'<string>([^<]+)</string>')
          .allMatches(block!.group(1)!)
          .map((m) => m.group(1))
          .toSet();
      expect(locales, {'fa', 'en'});
    });

    test('Keychain accessibility is chosen explicitly in Dart', () {
      final dart = read('lib/core/auth/secure_key_value.dart');
      expect(dart, contains('KeychainAccessibility.first_unlock_this_device'));
    });
  });
}
