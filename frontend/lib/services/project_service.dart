
import '../core/network/api_client.dart';

class ProjectService {
  final ApiClient _client = ApiClient();

  Future<Map<String, dynamic>> healthCheck() async {
    final result = await _client.get('/health');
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
}
