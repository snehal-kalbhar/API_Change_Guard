
import 'dart:io';

import '../core/network/api_client.dart';

class ProjectService {
  final ApiClient _client = ApiClient();

  // Check whether the backend is running.
  Future<Map<String, dynamic>> healthCheck() async {
    final result = await _client.get('/health');
    return Map<String, dynamic>.from(result);
  }

  // Fetch all registered projects.
  Future<Map<String, dynamic>> getProjects() async {
    final result = await _client.get('/projects');
    return Map<String, dynamic>.from(result);
  }

  // Create a new project.
  Future<Map<String, dynamic>> createProject({
    required String name,
    String description = '',
    String repositoryUrl = '',
  }) async {
    final result = await _client.post(
      '/projects',
      {
        'name': name,
        'description': description,
        'repository_url': repositoryUrl,
      },
    );
    return Map<String, dynamic>.from(result);
  }

  // Fetch one project's details.
  Future<Map<String, dynamic>> getProject(String projectId) async {
    final result = await _client.get('/projects/$projectId');
    return Map<String, dynamic>.from(result);
  }

  // Upload the initial OpenAPI baseline.
  Future<Map<String, dynamic>> uploadBaseline({
    required String projectId,
    required File file,
  }) async {
    final result = await _client.uploadFile(
      '/projects/$projectId/baseline',
      file,
    );
    return Map<String, dynamic>.from(result);
  }

  // Compare a new OpenAPI specification with the baseline.
  Future<Map<String, dynamic>> compareSpecification({
    required String projectId,
    required File file,
  }) async {
    final result = await _client.uploadFile(
      '/projects/$projectId/compare',
      file,
    );
    return Map<String, dynamic>.from(result);
  }

  // Analyze frontend code for potentially affected files.
  Future<Map<String, dynamic>> analyzeImpact({
    required String projectId,
    required Map<String, dynamic> apiChanges,
    String? frontendPath,
  }) async {
    final body = <String, dynamic>{
      'api_changes': apiChanges,
    };

    if (frontendPath != null && frontendPath.trim().isNotEmpty) {
      body['frontend_path'] = frontendPath;
    }

    final result = await _client.post(
      '/projects/$projectId/impact-analysis',
      body,
    );
    return Map<String, dynamic>.from(result);
  }

  // Ask the backend to propose a fix for supplied source code.
  // This does not modify the original file.
  Future<Map<String, dynamic>> generateFix({
    required String projectId,
    required Map<String, dynamic> apiChange,
    required String sourceCode,
  }) async {
    final result = await _client.post(
      '/projects/$projectId/generate-fix',
      {
        'api_change': apiChange,
        'source_code': sourceCode,
      },
    );
    return Map<String, dynamic>.from(result);
  }
}
