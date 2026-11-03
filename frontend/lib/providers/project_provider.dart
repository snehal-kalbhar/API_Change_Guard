
import 'package:flutter/foundation.dart';

import '../models/project_model.dart';
import '../services/project_service.dart';

class ProjectProvider extends ChangeNotifier {
  final List<ProjectModel> _projects = [];
  final ProjectService _service = ProjectService();

  List<ProjectModel> get projects => List.unmodifiable(_projects);

  bool _isLoading = false;
  String? _errorMessage;

  bool get isLoading => _isLoading;
  String? get errorMessage => _errorMessage;

  final Map<String, List<Map<String, dynamic>>> _comparisonHistory = {};
  final Map<String, bool> _historyLoading = {};
  final Map<String, String?> _historyErrors = {};

  List<Map<String, dynamic>> getComparisonHistory(String projectId) {
    return List.unmodifiable(_comparisonHistory[projectId] ?? []);
  }

  bool isHistoryLoading(String projectId) {
    return _historyLoading[projectId] ?? false;
  }

  String? historyError(String projectId) {
    return _historyErrors[projectId];
  }

  Future<void> loadProjects() async {
    _isLoading = true;
    _errorMessage = null;
    notifyListeners();

    try {
      final result = await _service.getProjects();

      _projects
        ..clear()
        ..addAll(
          result.map(
            (project) => ProjectModel(
              id: project['id']?.toString() ??
                  project['project_id']?.toString() ??
                  '',
              name: project['name']?.toString() ?? '',
              baseApiUrl: project['repository_url']?.toString() ?? '',
              description: project['description']?.toString() ?? '',
              createdAt: DateTime.tryParse(
                    project['created_at']?.toString() ?? '',
                  ) ??
                  DateTime.now(),
              hasBaseline: project['has_baseline'] == true,
              hasSource: project['has_source'] == true,
            ),
          ),
        );
    } catch (error) {
      _errorMessage = 'Unable to load projects: $error';
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  Future<void> loadComparisonHistory(String projectId) async {
    _historyLoading[projectId] = true;
    _historyErrors[projectId] = null;
    notifyListeners();

    try {
      final result = await _service.getComparisonHistory(projectId);
      final dynamic records = result['comparisons'] ?? result['history'] ?? [];

      if (records is List) {
        _comparisonHistory[projectId] = records
            .whereType<Map>()
            .map((item) => Map<String, dynamic>.from(item))
            .toList();
      } else {
        _comparisonHistory[projectId] = [];
      }
    } catch (error) {
      _historyErrors[projectId] =
          'Unable to load comparison history: $error';
    } finally {
      _historyLoading[projectId] = false;
      notifyListeners();
    }
  }

  // Fetch automatic Fix Preview data.
  Future<Map<String, dynamic>> getFixPreviewData(
    String projectId,
  ) async {
    _errorMessage = null;
    notifyListeners();

    try {
      return await _service.getFixPreviewData(projectId);
    } catch (error) {
      _errorMessage = 'Unable to load Fix Preview data: $error';
      notifyListeners();
      rethrow;
    }
  }

  Future<bool> addProject({
    required String name,
    required String baseApiUrl,
    required String description,
  }) async {
    _errorMessage = null;

    final cleanName = name.trim();
    final cleanUrl = baseApiUrl.trim();
    final uri = Uri.tryParse(cleanUrl);

    if (cleanName.isEmpty) {
      _errorMessage = 'Project name is required.';
      notifyListeners();
      return false;
    }

    if (uri == null ||
        !uri.hasAuthority ||
        (uri.scheme != 'http' && uri.scheme != 'https')) {
      _errorMessage = 'Enter a valid HTTP or HTTPS URL.';
      notifyListeners();
      return false;
    }

    try {
      final project = await _service.createProject(
        name: cleanName,
        baseApiUrl: cleanUrl,
        description: description.trim(),
      );

      _projects.add(
        ProjectModel(
          id: project['id']?.toString() ??
              project['project_id']?.toString() ??
              '',
          name: project['name']?.toString() ?? cleanName,
          baseApiUrl: project['repository_url']?.toString() ?? cleanUrl,
          description: project['description']?.toString() ??
              description.trim(),
          createdAt: DateTime.tryParse(
                project['created_at']?.toString() ?? '',
              ) ??
              DateTime.now(),
          hasBaseline: project['has_baseline'] == true,
          hasSource: project['has_source'] == true,
        ),
      );

      notifyListeners();
      return true;
    } catch (error) {
      _errorMessage = 'Unable to save project: $error';
      notifyListeners();
      return false;
    }
  }

  Future<Map<String, dynamic>> uploadProjectSource({
    required String projectId,
    required List<int> bytes,
    required String fileName,
  }) async {
    _errorMessage = null;
    notifyListeners();

    try {
      return await _service.uploadProjectSource(
        projectId: projectId,
        bytes: bytes,
        fileName: fileName,
      );
    } catch (error) {
      _errorMessage = 'Unable to upload project source: $error';
      rethrow;
    }
  }

  Future<Map<String, dynamic>> generateFix({
    required String projectId,
    required Map<String, dynamic> apiChange,
    required String sourceCode,
  }) async {
    _errorMessage = null;

    try {
      return await _service.generateFix(
        projectId: projectId,
        apiChange: apiChange,
        sourceCode: sourceCode,
      );
    } catch (error) {
      _errorMessage = 'Unable to generate fix: $error';
      rethrow;
    }
  }
}
