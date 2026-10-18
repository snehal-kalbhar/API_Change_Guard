
import 'dart:js_interop';
import 'package:web/web.dart' as web;

Future<bool> downloadTextFile(
  String fileName,
  String content,
) async {
  final blob = web.Blob(
    [content.toJS].toJS,
    web.BlobPropertyBag(
      type: 'text/plain;charset=utf-8',
    ),
  );

  final url = web.URL.createObjectURL(blob);

  final anchor = web.HTMLAnchorElement()
    ..href = url
    ..download = fileName
    ..style.display = 'none';

  web.document.body?.appendChild(anchor);
  anchor.click();
  anchor.remove();

  web.URL.revokeObjectURL(url);

  return true;
}
