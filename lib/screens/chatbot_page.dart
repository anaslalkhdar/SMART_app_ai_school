import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';
import 'package:path_provider/path_provider.dart';
import 'package:record/record.dart';

import '../services/chat_api.dart';

class _ChatMessage {
  const _ChatMessage({
    required this.text,
    required this.isUser,
    this.sources = const [],
    this.image,
    this.isVoice = false,
  });

  final String text;
  final bool isUser;
  final List<ChatSource> sources;
  final Uint8List? image;
  final bool isVoice;
}

class ChatbotPage extends StatefulWidget {
  const ChatbotPage({super.key});

  @override
  State<ChatbotPage> createState() => _ChatbotPageState();
}

class _ChatbotPageState extends State<ChatbotPage> {
  final _api = ChatApi();
  final _controller = TextEditingController();
  final _scroll = ScrollController();
  final _recorder = AudioRecorder();
  final _picker = ImagePicker();
  final _messages = <_ChatMessage>[
    const _ChatMessage(
      text:
          'Bonjour ! Je suis EMSI Chatbot. Posez une question sur l’école '
          '(filières, campus, admissions, stages…), par écrit, en audio '
          'ou avec une photo.',
      isUser: false,
    ),
  ];
  bool _loading = false;
  bool _recording = false;
  bool _transcribing = false;
  Uint8List? _pendingImage;

  bool get _busy => _loading || _transcribing;

  @override
  void dispose() {
    _controller.dispose();
    _scroll.dispose();
    _recorder.dispose();
    super.dispose();
  }

  void _addBotMessage(String text) {
    if (!mounted) return;
    setState(() => _messages.add(_ChatMessage(text: text, isUser: false)));
    _scrollToEnd();
  }

  Future<void> _send({String? text, bool voice = false}) async {
    final message = (text ?? _controller.text).trim();
    final image = _pendingImage;
    if ((message.isEmpty && image == null) || _loading) return;
    setState(() {
      _messages.add(_ChatMessage(
        text: message,
        isUser: true,
        image: image,
        isVoice: voice,
      ));
      _loading = true;
      _pendingImage = null;
      if (text == null) _controller.clear();
    });
    _scrollToEnd();

    try {
      final reply = await _api.ask(message, image: image);
      if (!mounted) return;
      setState(() {
        _messages.add(
          _ChatMessage(
            text: reply.answer,
            isUser: false,
            sources: reply.sources,
          ),
        );
      });
    } on ChatApiException catch (e) {
      _addBotMessage('Erreur : ${e.message}');
    } catch (_) {
      _addBotMessage('Erreur inattendue pendant l’appel au chatbot.');
    } finally {
      if (mounted) setState(() => _loading = false);
      _scrollToEnd();
    }
  }

  Future<void> _pickImage(ImageSource source) async {
    try {
      final file = await _picker.pickImage(
        source: source,
        maxWidth: 1280,
        maxHeight: 1280,
        imageQuality: 85,
      );
      if (file == null) return;
      final bytes = await file.readAsBytes();
      if (!mounted) return;
      setState(() => _pendingImage = bytes);
    } catch (e) {
      _addBotMessage('Impossible de charger l’image : $e');
    }
  }

  Future<void> _chooseImageSource() async {
    if (kIsWeb) {
      await _pickImage(ImageSource.gallery);
      return;
    }
    final source = await showModalBottomSheet<ImageSource>(
      context: context,
      builder: (context) => SafeArea(
        child: Wrap(
          children: [
            ListTile(
              leading: const Icon(Icons.photo_library_outlined),
              title: const Text('Choisir une photo'),
              onTap: () => Navigator.pop(context, ImageSource.gallery),
            ),
            ListTile(
              leading: const Icon(Icons.photo_camera_outlined),
              title: const Text('Prendre une photo'),
              onTap: () => Navigator.pop(context, ImageSource.camera),
            ),
          ],
        ),
      ),
    );
    if (source != null) await _pickImage(source);
  }

  Future<void> _toggleRecording() async {
    if (_recording) {
      await _stopRecording();
      return;
    }
    try {
      if (!await _recorder.hasPermission()) {
        _addBotMessage('Autorisez l’accès au micro pour envoyer un audio.');
        return;
      }
      final path = kIsWeb
          ? 'question.wav'
          : '${(await getTemporaryDirectory()).path}/emsi_question.wav';
      await _recorder.start(
        const RecordConfig(
          encoder: AudioEncoder.wav,
          sampleRate: 16000,
          numChannels: 1,
        ),
        path: path,
      );
      if (mounted) setState(() => _recording = true);
    } catch (e) {
      _addBotMessage('Impossible de démarrer l’enregistrement : $e');
    }
  }

  Future<void> _stopRecording() async {
    setState(() {
      _recording = false;
      _transcribing = true;
    });
    try {
      final path = await _recorder.stop();
      if (path == null) throw ChatApiException('Enregistrement vide.');
      // Sur le web, path est une URL blob ; ailleurs, un fichier local.
      final audio = await XFile(path).readAsBytes();
      final text = await _api.transcribe(audio);
      if (!mounted) return;
      setState(() => _transcribing = false);
      await _send(text: text, voice: true);
    } on ChatApiException catch (e) {
      _addBotMessage('Audio : ${e.message}');
    } catch (e) {
      _addBotMessage('Erreur pendant le traitement de l’audio : $e');
    } finally {
      if (mounted && _transcribing) setState(() => _transcribing = false);
    }
  }

  void _scrollToEnd() {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (!_scroll.hasClients) return;
      _scroll.animateTo(
        _scroll.position.maxScrollExtent,
        duration: const Duration(milliseconds: 250),
        curve: Curves.easeOut,
      );
    });
  }

  String get _statusText {
    if (_transcribing) return 'Transcription de l’audio…';
    if (_messages.isNotEmpty && _messages.last.image != null) {
      return 'Analyse de l’image… (peut prendre une minute)';
    }
    return 'Recherche dans la brochure…';
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('EMSI Chatbot'),
        centerTitle: true,
        backgroundColor: Colors.teal,
        foregroundColor: Colors.white,
      ),
      body: Column(
        children: [
          Expanded(
            child: ListView.builder(
              controller: _scroll,
              padding: const EdgeInsets.all(16),
              itemCount: _messages.length + (_busy ? 1 : 0),
              itemBuilder: (context, index) {
                if (_busy && index == _messages.length) {
                  return Align(
                    alignment: Alignment.centerLeft,
                    child: Padding(
                      padding: const EdgeInsets.symmetric(vertical: 8),
                      child: Row(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          const SizedBox(
                            width: 18,
                            height: 18,
                            child: CircularProgressIndicator(strokeWidth: 2),
                          ),
                          const SizedBox(width: 10),
                          Text(_statusText),
                        ],
                      ),
                    ),
                  );
                }
                return _Bubble(message: _messages[index]);
              },
            ),
          ),
          if (_pendingImage != null) _PendingImage(
            bytes: _pendingImage!,
            onRemove: () => setState(() => _pendingImage = null),
          ),
          if (_recording)
            const Padding(
              padding: EdgeInsets.only(bottom: 8),
              child: Row(
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  Icon(Icons.fiber_manual_record, color: Colors.red, size: 16),
                  SizedBox(width: 6),
                  Text('Enregistrement… appuyez sur stop pour envoyer'),
                ],
              ),
            ),
          SafeArea(
            child: Padding(
              padding: const EdgeInsets.fromLTRB(12, 0, 12, 12),
              child: Row(
                children: [
                  IconButton(
                    tooltip: 'Envoyer une photo',
                    onPressed: _busy || _recording ? null : _chooseImageSource,
                    icon: const Icon(Icons.add_photo_alternate_outlined),
                  ),
                  IconButton(
                    tooltip: _recording ? 'Arrêter et envoyer' : 'Enregistrer un audio',
                    onPressed: _busy ? null : _toggleRecording,
                    color: _recording ? Colors.red : null,
                    icon: Icon(_recording ? Icons.stop_circle : Icons.mic_none),
                  ),
                  Expanded(
                    child: TextField(
                      controller: _controller,
                      enabled: !_busy && !_recording,
                      minLines: 1,
                      maxLines: 4,
                      textInputAction: TextInputAction.send,
                      onSubmitted: (_) => _send(),
                      decoration: InputDecoration(
                        hintText: _pendingImage != null
                            ? 'Question sur la photo (optionnel)…'
                            : 'Votre question sur l’EMSI…',
                        border: const OutlineInputBorder(),
                      ),
                    ),
                  ),
                  const SizedBox(width: 8),
                  FilledButton(
                    onPressed: _busy || _recording ? null : _send,
                    child: const Icon(Icons.send),
                  ),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }
}

class _PendingImage extends StatelessWidget {
  const _PendingImage({required this.bytes, required this.onRemove});

  final Uint8List bytes;
  final VoidCallback onRemove;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.fromLTRB(12, 0, 12, 8),
      child: Align(
        alignment: Alignment.centerLeft,
        child: Stack(
          children: [
            ClipRRect(
              borderRadius: BorderRadius.circular(10),
              child: Image.memory(bytes, height: 90, fit: BoxFit.cover),
            ),
            Positioned(
              top: 2,
              right: 2,
              child: InkWell(
                onTap: onRemove,
                child: const CircleAvatar(
                  radius: 12,
                  backgroundColor: Colors.black54,
                  child: Icon(Icons.close, size: 16, color: Colors.white),
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _Bubble extends StatelessWidget {
  const _Bubble({required this.message});

  final _ChatMessage message;

  @override
  Widget build(BuildContext context) {
    final align = message.isUser ? Alignment.centerRight : Alignment.centerLeft;
    final color = message.isUser
        ? Colors.teal
        : Theme.of(context).colorScheme.surfaceContainerHighest;
    final textColor = message.isUser ? Colors.white : Colors.black87;

    return Align(
      alignment: align,
      child: ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: 520),
        child: Container(
          margin: const EdgeInsets.symmetric(vertical: 6),
          padding: const EdgeInsets.all(12),
          decoration: BoxDecoration(
            color: color,
            borderRadius: BorderRadius.circular(14),
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              if (message.image != null) ...[
                ClipRRect(
                  borderRadius: BorderRadius.circular(10),
                  child: Image.memory(message.image!, height: 180, fit: BoxFit.cover),
                ),
                if (message.text.isNotEmpty) const SizedBox(height: 8),
              ],
              if (message.text.isNotEmpty)
                Row(
                  mainAxisSize: MainAxisSize.min,
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    if (message.isVoice) ...[
                      Icon(Icons.mic, size: 16, color: textColor),
                      const SizedBox(width: 4),
                    ],
                    Flexible(
                      child: Text(
                        message.text,
                        style: TextStyle(color: textColor, height: 1.35),
                      ),
                    ),
                  ],
                ),
              if (message.sources.isNotEmpty) ...[
                const SizedBox(height: 10),
                Text(
                  'Sources RAG',
                  style: TextStyle(
                    color: textColor.withValues(alpha: 0.9),
                    fontWeight: FontWeight.bold,
                    fontSize: 12,
                  ),
                ),
                const SizedBox(height: 4),
                ...message.sources.take(3).map(
                  (source) => Padding(
                    padding: const EdgeInsets.only(top: 4),
                    child: Text(
                      '• (${source.score.toStringAsFixed(2)}) '
                      '${source.text.length > 140 ? '${source.text.substring(0, 140)}…' : source.text}',
                      style: TextStyle(
                        color: textColor.withValues(alpha: 0.85),
                        fontSize: 11,
                      ),
                    ),
                  ),
                ),
              ],
            ],
          ),
        ),
      ),
    );
  }
}
