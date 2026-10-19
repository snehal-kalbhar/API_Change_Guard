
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
              id: project['id']?.toString() ?? '',
              name: project['name']?.toString() ?? '',
              baseApiUrl:
                  project['repository_url']?.toString() ?? '',
              description:
                  project['description']?.toString() ?? '',
              createdAt: DateTime.tryParse(
                    project['created_at']?.toString() ?? '',
                  ) ??
                  DateTime.now(),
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
          id: project['id']?.toString() ?? '',
          name: project['name']?.toString() ?? cleanName,
          baseApiUrl:
              project['repository_url']?.toString() ?? cleanUrl,
          description:
              project['description']?.toString() ??
                  description.trim(),
          createdAt: DateTime.tryParse(
                project['created_at']?.toString() ?? '',
              ) ??
              DateTime.now(),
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
    // Upload a frontend project ZIP through the service.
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

  // Generate a proposed fix through the existing service.
  // The original source code is not modified by this method.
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
