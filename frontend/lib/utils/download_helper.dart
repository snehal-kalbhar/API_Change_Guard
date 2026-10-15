
import 'download_helper_stub.dart'
    if (dart.library.html) 'download_helper_web.dart' as platform;

Future<bool> downloadTextFile(
  String fileName,
  String content,
) {
  return platform.downloadTextFile(fileName, content);
}
