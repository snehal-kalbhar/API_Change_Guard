
import '../core/network/api_client.dart';

class ProjectService {
  final ApiClient _client = ApiClient();

  Future<Map<String, dynamic>> healthCheck() async {
    final result = await _client.get('/health');
    return Map<String, dynamic>.from(result);
  }

  Future<Map<String, dynamic>> getDashboardSummary() async {
    final result = await _client.get('/dashboard/summary');
    return Map<String, dynamic>.from(result);
  }

  Future<List<Map<String, dynamic>>> getProjects() async {
    final result = await _client.get('/projects');
    final projects = result['projects'] as List<dynamic>;

    return projects
        .map((project) => Map<String, dynamic>.from(project))
        .toList();
  }

  Future<Map<String, dynamic>> createProject({
    required String name,
    required String baseApiUrl,
    required String description,
  }) async {
    final result = await _client.post('/projects', {
      'name': name.trim(),
      'description': description.trim(),
      'repository_url': baseApiUrl.trim(),
    });

    return Map<String, dynamic>.from(result['project']);
  }

  Future<Map<String, dynamic>> getProject(String projectId) async {
    final result = await _client.get('/projects/$projectId');
    return Map<String, dynamic>.from(result['project']);
  }

  Future<Map<String, dynamic>> getComparisonHistory(
    String projectId,
  ) async {
    final result = await _client.get(
      '/projects/$projectId/comparisons',
    );
    return Map<String, dynamic>.from(result);
  }

  Future<Map<String, dynamic>> getComparisonDetails({
    required String projectId,
    required String comparisonId,
  }) async {
    final result = await _client.get(
      '/projects/$projectId/comparisons/$comparisonId',
    );
    return Map<String, dynamic>.from(result);
  }

  // Fetch automatic data for Fix Preview.
  Future<Map<String, dynamic>> getFixPreviewData(
    String projectId,
  ) async {
    final result = await _client.get(
      '/projects/$projectId/fix-preview-data',
    );

    return Map<String, dynamic>.from(result);
  }

  Future<Map<String, dynamic>> uploadBaseline({
    required String projectId,
    required List<int> bytes,
    required String fileName,
  }) async {
    final result = await _client.uploadBytes(
      '/projects/$projectId/baseline',
      bytes: bytes,
      fileName: fileName,
    );
    return Map<String, dynamic>.from(result);
  }

  Future<Map<String, dynamic>> compareSpecification({
    required String projectId,
    required List<int> bytes,
    required String fileName,
  }) async {
    final result = await _client.uploadBytes(
      '/projects/$projectId/compare',
      bytes: bytes,
      fileName: fileName,
    );
    return Map<String, dynamic>.from(result);
  }

  Future<Map<String, dynamic>> uploadProjectSource({
    required String projectId,
    required List<int> bytes,
    required String fileName,
  }) async {
    final result = await _client.uploadBytes(
      '/projects/$projectId/source',
      bytes: bytes,
      fileName: fileName,
    );
    return Map<String, dynamic>.from(result);
  }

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
