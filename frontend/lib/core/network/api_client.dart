
import 'dart:convert';

import 'package:http/http.dart' as http;

import '../constants/api_constants.dart';

class ApiClient {
  final String baseUrl = ApiConstants.baseUrl;

  // GET request
  Future<dynamic> get(String endpoint) async {
    final response = await http.get(
      Uri.parse('$baseUrl$endpoint'),
    );

    return _handleResponse(response);
  }

  // POST request with JSON body
  Future<dynamic> post(
    String endpoint,
    Map<String, dynamic> body,
  ) async {
    final response = await http.post(
      Uri.parse('$baseUrl$endpoint'),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode(body),
    );

    return _handleResponse(response);
  }

  // POST request with file bytes (supports Flutter Web)
  Future<dynamic> uploadBytes(
    String endpoint, {
    required List<int> bytes,
    required String fileName,
  }) async {
    final request = http.MultipartRequest(
      'POST',
      Uri.parse('$baseUrl$endpoint'),
    );

    request.files.add(
      http.MultipartFile.fromBytes(
        'file',
        bytes,
        filename: fileName,
      ),
    );

    final streamedResponse = await request.send();
    final response = await http.Response.fromStream(
      streamedResponse,
    );

    return _handleResponse(response);
  }

  // Handle successful responses and errors
  dynamic _handleResponse(http.Response response) {
    if (response.body.isEmpty) {
      if (response.statusCode >= 200 &&
          response.statusCode < 300) {
        return <String, dynamic>{};
      }

      throw Exception(
        'Request failed: ${response.statusCode}',
      );
    }

    final dynamic decodedBody = jsonDecode(response.body);

    if (response.statusCode >= 200 &&
        response.statusCode < 300) {
      return decodedBody;
    }

    if (decodedBody is Map<String, dynamic>) {
      throw Exception(
        decodedBody['error'] ??
            decodedBody['message'] ??
            'Request failed: ${response.statusCode}',
      );
    }

    throw Exception(
      'Request failed: ${response.statusCode}',
    );
  }
}
