import 'dart:js_interop';

@JS('window.location.href')
external String get locationHref;

Uri captureLaunchUri() => Uri.parse(locationHref);
