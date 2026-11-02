import '../core/network/api_client.dart';

class ProjectService {
  final ApiClient _client = ApiClient();

  // Check whether the backend is running.
  Future<Map<String, dynamic>> healthCheck() async {
    final result = await _client.get('/health');
    return Map<String, dynamic>.from(result);
  }

  // Fetch all registered projects for the dashboard.
  Future<List<Map<String, dynamic>>> getProjects() async {
    final result = await _client.get('/projects');
    final projects = result['projects'] as List<dynamic>;

    return projects
        .map((project) => Map<String, dynamic>.from(project))
        .toList();
  }

  // Create a project using the dashboard's expected interface.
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

  // Fetch one project's details.
  Future<Map<String, dynamic>> getProject(String projectId) async {
    final result = await _client.get('/projects/$projectId');
    return Map<String, dynamic>.from(result['project']);
  }

  // Upload the initial OpenAPI baseline.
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

  // Compare a new OpenAPI specification with the baseline.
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

  // Upload a frontend project ZIP.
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

  // Analyze frontend code for potentially affected files.
  Future<Map<String, dynamic>> analyzeImpact({
    required String projectId,
    required Map<String, dynamic> apiChanges,
    String? frontendPath,
  }) async {
    final body = <String, dynamic>{'api_changes': apiChanges};

    if (frontendPath != null && frontendPath.trim().isNotEmpty) {
      body['frontend_path'] = frontendPath;
    }

    final result = await _client.post(
      '/projects/$projectId/impact-analysis',
      body,
    );
    return Map<String, dynamic>.from(result);
  }

  // Propose a fix without modifying the original source file.
  Future<Map<String, dynamic>> generateFix({
    required String projectId,
    required Map<String, dynamic> apiChange,
    String? sourceCode,
    String? filePath,
  }) async {
    final hasSourceCode = sourceCode != null && sourceCode.trim().isNotEmpty;
    final hasFilePath = filePath != null && filePath.trim().isNotEmpty;

    if (hasSourceCode == hasFilePath) {
      throw ArgumentError('Provide exactly one of sourceCode or filePath.');
    }

    final body = <String, dynamic>{
      'api_change': apiChange,
      if (hasSourceCode) 'source_code': sourceCode,
      if (hasFilePath) 'file_path': filePath,
    };

    final result = await _client.post(
      '/projects/$projectId/generate-fix',
      body,
    );

    return Map<String, dynamic>.from(result);
  }
}
