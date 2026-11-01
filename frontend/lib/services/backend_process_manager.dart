import 'dart:io';

import 'package:flutter/foundation.dart';

import '../core/constants/api_constants.dart';

class BackendProcessManager {
  BackendProcessManager._();

  static final BackendProcessManager instance = BackendProcessManager._();

  Process? _backendProcess;
  bool _isStarting = false;

  /// Ensures the local Flask backend is available.
  ///
  /// Reuses an already-running backend instead of starting a duplicate.
  Future<bool> ensureRunning() async {
    if (!Platform.isWindows || !kDebugMode) {
      return await _isBackendHealthy();
    }

    if (await _isBackendHealthy()) {
      debugPrint('API ChangeGuard backend is already running.');
      return true;
    }

    if (_isStarting) {
      return _waitForBackend();
    }

    _isStarting = true;

    try {
      final projectRoot = _findProjectRoot();

      if (projectRoot == null) {
        debugPrint('Could not locate the API ChangeGuard backend.');
        return false;
      }

      final backendDirectory = Directory(
        '${projectRoot.path}${Platform.pathSeparator}backend',
      );

      final pythonExecutable = File(
        '${backendDirectory.path}${Platform.pathSeparator}'
        'venv${Platform.pathSeparator}Scripts${Platform.pathSeparator}'
        'python.exe',
      );

      final runFile = File(
        '${backendDirectory.path}${Platform.pathSeparator}run.py',
      );

      if (!backendDirectory.existsSync() ||
          !pythonExecutable.existsSync() ||
          !runFile.existsSync()) {
        debugPrint('Required backend files were not found.');
        return false;
      }

      debugPrint('Starting API ChangeGuard backend...');

      _backendProcess = await Process.start(
        pythonExecutable.path,
        ['run.py'],
        workingDirectory: backendDirectory.path,
        mode: ProcessStartMode.normal,
      );

      // Drain output streams to prevent the child process from blocking.
      _backendProcess!.stdout
          .transform(const SystemEncoding().decoder)
          .listen((output) => debugPrint('[Backend] $output'));

      _backendProcess!.stderr
          .transform(const SystemEncoding().decoder)
          .listen((output) => debugPrint('[Backend Error] $output'));

      return await _waitForBackend();
    } catch (error, stackTrace) {
      debugPrint('Backend startup failed: $error');
      debugPrintStack(stackTrace: stackTrace);
      return false;
    } finally {
      _isStarting = false;
    }
  }

  /// Finds the repository root from the current directory or executable path.
  Directory? _findProjectRoot() {
    final startingDirectories = [
      Directory.current.absolute,
      File(Platform.resolvedExecutable).parent.absolute,
    ];

    for (final startingDirectory in startingDirectories) {
      var directory = startingDirectory;

      while (true) {
        final runFile = File(
          '${directory.path}${Platform.pathSeparator}'
          'backend${Platform.pathSeparator}run.py',
        );

        final pythonExecutable = File(
          '${directory.path}${Platform.pathSeparator}'
          'backend${Platform.pathSeparator}'
          'venv${Platform.pathSeparator}Scripts${Platform.pathSeparator}'
          'python.exe',
        );

        if (runFile.existsSync() && pythonExecutable.existsSync()) {
          return directory;
        }

        final parent = directory.parent;

        if (parent.path == directory.path) {
          break;
        }

        directory = parent;
      }
    }

    return null;
  }

  /// Waits up to 30 seconds for Flask to become healthy.
  Future<bool> _waitForBackend() async {
    for (var attempt = 0; attempt < 30; attempt++) {
      if (await _isBackendHealthy()) {
        debugPrint('API ChangeGuard backend is ready.');
        return true;
      }

      await Future<void>.delayed(const Duration(seconds: 1));
    }

    debugPrint('Backend did not become healthy within 30 seconds.');
    return false;
  }

  /// Checks whether the Flask health endpoint is responding.
  Future<bool> _isBackendHealthy() async {
    final client = HttpClient()..connectionTimeout = const Duration(seconds: 2);

    try {
      final uri = Uri.parse('${ApiConstants.baseUrl}${ApiConstants.health}');

      final request = await client
          .getUrl(uri)
          .timeout(const Duration(seconds: 3));

      final response = await request.close().timeout(
        const Duration(seconds: 3),
      );

      await response.drain<void>();

      return response.statusCode >= 200 && response.statusCode < 300;
    } catch (_) {
      return false;
    } finally {
      client.close(force: true);
    }
  }
}
