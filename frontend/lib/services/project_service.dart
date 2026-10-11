import '../core/network/api_client.dart';

class ProjectService {
  final ApiClient _client = ApiClient();

  Future<Map<String, dynamic>> healthCheck() async {
    final result = await _client.get('/health');

    return Map<String, dynamic>.from(result);
  }
}

