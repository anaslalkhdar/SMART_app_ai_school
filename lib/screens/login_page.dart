import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:supabase_flutter/supabase_flutter.dart';
import 'package:url_launcher/url_launcher.dart';

class LoginPage extends StatefulWidget {
  const LoginPage({super.key});

  @override
  State<LoginPage> createState() => _LoginPageState();
}

class _LoginPageState extends State<LoginPage> {
  final _formKey = GlobalKey<FormState>();
  final _emailController = TextEditingController();
  final _passwordController = TextEditingController();
  bool _passwordVisible = false;
  bool _loading = false;
  bool _sendingReset = false;

  @override
  void dispose() {
    _emailController.dispose();
    _passwordController.dispose();
    super.dispose();
  }

  void _message(String message) {
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(content: Text(message)),
    );
  }

  Future<void> _login() async {
    if (!_formKey.currentState!.validate()) return;
    setState(() => _loading = true);
    try {
      await Supabase.instance.client.auth.signInWithPassword(
        email: _emailController.text.trim(),
        password: _passwordController.text,
      );
      // AuthGate affiche automatiquement HomePage.
    } on AuthException catch (e) {
      _message('Connexion impossible : ${e.message}');
    } catch (e) {
      _message('Erreur de connexion : $e');
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  bool _isGmail(String email) {
    final domain = email.toLowerCase().split('@').last;
    return domain == 'gmail.com' || domain == 'googlemail.com';
  }

  bool _isRateLimited(AuthException error) {
    final message = error.message.toLowerCase();
    final code = (error.code ?? '').toLowerCase();
    return error.statusCode == '429' ||
        code.contains('rate_limit') ||
        message.contains('rate limit') ||
        message.contains('security purposes') ||
        message.contains('only request this after');
  }

  bool _isHourlyEmailLimit(AuthException error) {
    final message = error.message.toLowerCase();
    final code = (error.code ?? '').toLowerCase();
    return code == 'over_email_send_rate_limit' ||
        message.contains('email rate limit');
  }

  Future<void> _sendResetEmail(String email) async {
    if (!kIsWeb) {
      await Supabase.instance.client.auth.resetPasswordForEmail(email);
      return;
    }
    final origin = Uri.base.origin;
    for (final redirect in ['$origin/reset-password', '$origin/']) {
      try {
        await Supabase.instance.client.auth.resetPasswordForEmail(
          email,
          redirectTo: redirect,
        );
        return;
      } on AuthException catch (error) {
        final rejected = error.message.toLowerCase().contains('redirect');
        if (!rejected) rethrow;
      }
    }
    await Supabase.instance.client.auth.resetPasswordForEmail(email);
  }

  Future<void> _openGmail(String email) async {
    final uri = Uri.parse(
      'https://mail.google.com/mail/u/0/?authuser=${Uri.encodeComponent(email)}#search/newer_than%3A1d',
    );
    final opened = await launchUrl(
      uri,
      mode: LaunchMode.externalApplication,
      webOnlyWindowName: '_blank',
    );
    if (!opened) {
      _message('Impossible d’ouvrir Gmail. Allez sur mail.google.com.');
    }
  }

  Future<void> _gmailDialog({
    required String title,
    required String text,
    required String email,
  }) async {
    if (!mounted) return;
    await showDialog<void>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        title: Text(title),
        content: Text(text),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(dialogContext),
            child: const Text('Fermer'),
          ),
          FilledButton.icon(
            onPressed: () {
              Navigator.pop(dialogContext);
              _openGmail(email);
            },
            icon: const Icon(Icons.mail_outline),
            label: const Text('Ouvrir Gmail'),
          ),
        ],
      ),
    );
  }

  Future<void> _forgotPassword() async {
    final email = _emailController.text.trim();
    if (!RegExp(r'^[^@\s]+@[^@\s]+\.[^@\s]+$').hasMatch(email)) {
      _message('Saisissez un email valide avant de réinitialiser le mot de passe.');
      return;
    }
    if (!_isGmail(email)) {
      _message('Utilisez une adresse Gmail (@gmail.com) pour recevoir le lien.');
      return;
    }

    setState(() => _sendingReset = true);
    try {
      await _sendResetEmail(email);
      await _gmailDialog(
        title: 'Lien envoyé sur Gmail',
        text: 'Un email a été envoyé à $email. Ouvrez Gmail et cliquez sur le lien : '
            'l’application affichera la page pour choisir un nouveau mot de passe. '
            'Pensez aux courriers indésirables.',
        email: email,
      );
    } on AuthException catch (e) {
      if (_isRateLimited(e)) {
        final hourly = _isHourlyEmailLimit(e);
        await _gmailDialog(
          title: hourly ? 'Limite Supabase atteinte' : 'Patientez une minute',
          text: hourly
              ? 'Le service email gratuit de Supabase n’envoie que 2 messages par heure pour tout le projet. '
                  'L’application ne peut pas augmenter cette limite. '
                  'Ouvrez Gmail pour le lien déjà reçu, ou branchez Gmail en SMTP dans Supabase pour en recevoir plusieurs.'
              : 'Supabase impose une minute entre deux emails pour la même adresse. Réessayez juste après.',
          email: email,
        );
        return;
      }
      _message('Erreur : ${e.message}');
    } catch (_) {
      _message('Envoi impossible pour le moment.');
    } finally {
      if (mounted) setState(() => _sendingReset = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Connexion — Supabase'),
        centerTitle: true,
        backgroundColor: Colors.teal,
        foregroundColor: Colors.white,
      ),
      body: Center(
        child: SingleChildScrollView(
          padding: const EdgeInsets.all(24),
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 440),
            child: Form(
              key: _formKey,
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  const Icon(Icons.lock_person, size: 74, color: Colors.teal),
                  const SizedBox(height: 16),
                  const Text(
                    'Bienvenue sur Smart_App',
                    textAlign: TextAlign.center,
                    style: TextStyle(fontSize: 25, fontWeight: FontWeight.bold),
                  ),
                  const SizedBox(height: 30),
                  TextFormField(
                    controller: _emailController,
                    keyboardType: TextInputType.emailAddress,
                    autofillHints: const [AutofillHints.email],
                    decoration: const InputDecoration(
                      labelText: 'Email',
                      prefixIcon: Icon(Icons.email_outlined),
                      border: OutlineInputBorder(),
                    ),
                    validator: (v) {
                      if (v == null ||
                          !RegExp(r'^[^@\s]+@[^@\s]+\.[^@\s]+$')
                              .hasMatch(v.trim())) {
                        return 'Email invalide';
                      }
                      return null;
                    },
                  ),
                  const SizedBox(height: 18),
                  TextFormField(
                    controller: _passwordController,
                    obscureText: !_passwordVisible,
                    autofillHints: const [AutofillHints.password],
                    decoration: InputDecoration(
                      labelText: 'Mot de passe',
                      prefixIcon: const Icon(Icons.lock_outline),
                      border: const OutlineInputBorder(),
                      suffixIcon: IconButton(
                        onPressed: () => setState(
                          () => _passwordVisible = !_passwordVisible,
                        ),
                        icon: Icon(_passwordVisible
                            ? Icons.visibility
                            : Icons.visibility_off),
                      ),
                    ),
                    validator: (v) => (v == null || v.isEmpty)
                        ? 'Mot de passe obligatoire'
                        : null,
                  ),
                  const SizedBox(height: 20),
                  FilledButton(
                    onPressed: _loading ? null : _login,
                    child: Padding(
                      padding: const EdgeInsets.all(12),
                      child: _loading
                          ? const SizedBox(
                              height: 20, width: 20,
                              child: CircularProgressIndicator(strokeWidth: 2),
                            )
                          : const Text('Se connecter'),
                    ),
                  ),
                  TextButton.icon(
                    onPressed: _loading || _sendingReset ? null : _forgotPassword,
                    icon: _sendingReset
                        ? const SizedBox(
                            height: 16,
                            width: 16,
                            child: CircularProgressIndicator(strokeWidth: 2),
                          )
                        : const Icon(Icons.mail_outline),
                    label: const Text('Mot de passe oublié ? Ouvrir Gmail'),
                  ),
                  TextButton(
                    onPressed: _loading || _sendingReset
                        ? null
                        : () => Navigator.pushNamed(context, '/register'),
                    child: const Text('Pas de compte ? S’inscrire'),
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}
