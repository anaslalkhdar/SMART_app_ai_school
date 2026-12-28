import 'dart:convert';
import 'dart:typed_data';

import 'package:http/http.dart' as http;

import '../api_config.dart';

class ChatSource {
  const ChatSource({required this.text, required this.score, this.source});

  final String text;
  final double score;
  final String? source;

  factory ChatSource.fromJson(Map<String, dynamic> json) => ChatSource(
        text: (json['text'] ?? '').toString(),
        score: (json['score'] as num?)?.toDouble() ?? 0,
        source: json['source']?.toString(),
      );
}

class ChatReply {
  const ChatReply({
    required this.answer,
    required this.sources,
    this.imageDescription,
  });

  final String answer;
  final List<ChatSource> sources;
  final String? imageDescription;

  factory ChatReply.fromJson(Map<String, dynamic> json) => ChatReply(
        answer: (json['answer'] ?? '').toString(),
        sources: (json['sources'] as List<dynamic>? ?? [])
            .whereType<Map<String, dynamic>>()
            .map(ChatSource.fromJson)
            .toList(),
        imageDescription: json['image_description']?.toString(),
      );
}

class ChatApiException implements Exception {
  ChatApiException(this.message);
  final String message;

  @override
  String toString() => message;
}

class ChatApi {
  ChatApi({http.Client? client, String? baseUrl})
      : _client = client ?? http.Client(),
        _baseUrl = baseUrl ?? ApiConfig.baseUrl;

  final http.Client _client;
  final String _baseUrl;

  Future<ChatReply> ask(
    String message, {
    Uint8List? image,
    String? sessionId,
  }) async {
    final uri = Uri.parse('$_baseUrl/chat');
    // Le modèle vision local peut prendre plusieurs minutes sur CPU.
    final timeout = Duration(seconds: image == null ? 120 : 600);
    final response = await _send(
      uri,
      () => _client
          .post(
            uri,
            headers: {'Content-Type': 'application/json'},
            body: jsonEncode({
              'message': message,
              'image_base64': ?(image == null ? null : base64Encode(image)),
              'session_id': ?sessionId,
            }),
          )
          .timeout(timeout),
    );
    return ChatReply.fromJson(_decodeMap(response));
  }

  Future<String> transcribe(Uint8List audio, {String filename = 'question.wav'}) async {
    final uri = Uri.parse('$_baseUrl/transcribe');
    final request = http.MultipartRequest('POST', uri)
      ..files.add(http.MultipartFile.fromBytes('file', audio, filename: filename));
    final response = await _send(
      uri,
      () async => http.Response.fromStream(
        await _client.send(request).timeout(const Duration(seconds: 300)),
      ),
    );
    return (_decodeMap(response)['text'] ?? '').toString();
  }

  Future<http.Response> _send(
    Uri uri,
    Future<http.Response> Function() call,
  ) async {
    late final http.Response response;
    try {
      response = await call();
    } catch (_) {
      throw ChatApiException(
        'Backend injoignable ($uri). Lancez FastAPI, Qdrant et Ollama.',
      );
    }
    if (response.statusCode >= 400) {
      String detail = response.body;
      try {
        final decoded = jsonDecode(response.body);
        if (decoded is Map && decoded['detail'] != null) {
          detail = decoded['detail'].toString();
        }
      } catch (_) {}
      throw ChatApiException(detail);
    }
    return response;
  }

  Map<String, dynamic> _decodeMap(http.Response response) {
    final decoded = jsonDecode(utf8.decode(response.bodyBytes));
    if (decoded is! Map<String, dynamic>) {
      throw ChatApiException('Réponse API invalide.');
    }
    return decoded;
  }
}
