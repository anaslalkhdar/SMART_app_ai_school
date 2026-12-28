import 'recovery_link_uri.dart';

/// Adresse exacte ouverte par le lien Gmail, lue avant que Supabase
/// ne retire les jetons de l’URL.
class RecoveryLink {
  static Uri launchUri = Uri.base;

  static void capture() {
    launchUri = captureLaunchUri();
  }

  static Map<String, String> get parameters {
    final values = {...launchUri.queryParameters};
    final fragment = launchUri.fragment;
    if (fragment.isEmpty) return values;
    final query = fragment.contains('?') ? fragment.split('?').last : fragment;
    try {
      values.addAll(Uri.splitQueryString(query));
    } catch (_) {}
    return values;
  }

  static bool get hasCredentials {
    final values = parameters;
    return values.containsKey('code') || values.containsKey('access_token');
  }

  static bool get isRecovery {
    final path = launchUri.path;
    final values = parameters;
    return path.endsWith('/reset-password') ||
        values['type'] == 'recovery' ||
        hasCredentials;
  }
}
