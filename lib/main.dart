import 'package:flutter/material.dart';
import 'package:supabase_flutter/supabase_flutter.dart';

import 'recovery_link.dart';
import 'supabase_config.dart';
import 'screens/home_page.dart';
import 'screens/login_page.dart';
import 'screens/register_page.dart';
import 'screens/reset_password_page.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  RecoveryLink.capture();
  await Supabase.initialize(
    url: SupabaseConfig.url,
    publishableKey: SupabaseConfig.publishableKey,
    authOptions: const FlutterAuthClientOptions(
      authFlowType: AuthFlowType.implicit,
    ),
  );
  final auth = Supabase.instance.client.auth;
  if (RecoveryLink.hasCredentials && auth.currentSession == null) {
    try {
      await auth.getSessionFromUrl(RecoveryLink.launchUri);
    } catch (_) {}
  }
  runApp(const MyApp());
}

class MyApp extends StatelessWidget {
  const MyApp({super.key});

  @override
  Widget build(BuildContext context) => MaterialApp(
    debugShowCheckedModeBanner: false,
    title: 'Smart_App Supabase',
    theme: ThemeData(
      colorScheme: ColorScheme.fromSeed(seedColor: Colors.teal),
      useMaterial3: true,
    ),
    onGenerateRoute: (settings) {
      if (settings.name == '/register') {
        return MaterialPageRoute<void>(builder: (_) => const RegisterPage());
      }
      return MaterialPageRoute<void>(
        settings: settings,
        builder: (_) => const AppRoot(),
      );
    },
  );
}

class AppRoot extends StatefulWidget {
  const AppRoot({super.key});

  @override
  State<AppRoot> createState() => _AppRootState();
}

class _AppRootState extends State<AppRoot> {
  bool _reset = RecoveryLink.isRecovery;

  @override
  Widget build(BuildContext context) {
    if (_reset) {
      return ResetPasswordPage(
        onDone: () {
          if (!mounted) return;
          setState(() => _reset = false);
        },
      );
    }
    return const AuthGate();
  }
}

class AuthGate extends StatelessWidget {
  const AuthGate({super.key});

  @override
  Widget build(BuildContext context) {
    final auth = Supabase.instance.client.auth;
    return StreamBuilder<AuthState>(
      stream: auth.onAuthStateChange,
      builder: (context, snapshot) {
        if (snapshot.data?.event == AuthChangeEvent.signedOut) {
          return const LoginPage();
        }
        final session = snapshot.data?.session ?? auth.currentSession;
        return session == null ? const LoginPage() : const HomePage();
      },
    );
  }
}
