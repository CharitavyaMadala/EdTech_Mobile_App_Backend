import 'dart:convert';

import 'package:material_ui/material_ui.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:http/http.dart' as http;
import 'package:razorpay_flutter/razorpay_flutter.dart';
import 'package:webview_flutter/webview_flutter.dart';

void main() {
  runApp(const EdTechApp());
}

// ==========================================
// API CONFIGURATION
// ==========================================

const String baseUrl = 'http://127.0.0.1:8000/api/';

const FlutterSecureStorage secureStorage = FlutterSecureStorage();

// ==========================================
// MAIN APP
// ==========================================

class EdTechApp extends StatelessWidget {
  const EdTechApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      debugShowCheckedModeBanner: false,
      title: 'EdTech App',

      theme: ThemeData(
        colorScheme: ColorScheme.fromSeed(seedColor: Colors.indigo),
        useMaterial3: true,
      ),
      home: const AuthGate(),
    );
  }
}

// ==========================================
// API SERVICE
// ==========================================

class ApiService {
  static String _errorMessage(dynamic data) {
    if (data is Map) {
      if (data.containsKey('error')) {
        return data['error'].toString();
      }

      if (data.containsKey('detail')) {
        return data['detail'].toString();
      }

      return data.entries
          .map((entry) {
            final value = entry.value;

            if (value is List) {
              return '${entry.key}: ${value.join(', ')}';
            }

            return '${entry.key}: $value';
          })
          .join('\n');
    }

    return data.toString();
  }

  static Map<String, dynamic> _unwrapMap(dynamic decoded) {
    if (decoded is Map) {
      if (decoded['data'] is Map) {
        return Map<String, dynamic>.from(decoded['data']);
      }

      return Map<String, dynamic>.from(decoded);
    }

    throw Exception('Invalid response from server.');
  }

  // NORMAL POST REQUEST

  static Future<Map<String, dynamic>> post(
    String endpoint,
    Map<String, dynamic> data,
  ) async {
    final response = await http.post(
      Uri.parse('$baseUrl$endpoint'),
      headers: {
        'Content-Type': 'application/json',
        'Accept': 'application/json',
      },
      body: jsonEncode(data),
    );

    final dynamic decoded = jsonDecode(response.body);

    if (response.statusCode >= 200 && response.statusCode < 300) {
      return _unwrapMap(decoded);
    }

    throw Exception(_errorMessage(decoded));
  }

  // REFRESH ACCESS TOKEN

  static Future<String?> _refreshAccessToken() async {
    final refreshToken = await secureStorage.read(key: 'refresh_token');

    if (refreshToken == null || refreshToken.isEmpty) {
      return null;
    }

    final response = await http.post(
      Uri.parse('${baseUrl}token/refresh/'),
      headers: {
        'Content-Type': 'application/json',
        'Accept': 'application/json',
      },
      body: jsonEncode({'refresh': refreshToken}),
    );

    if (response.statusCode != 200) {
      await secureStorage.delete(key: 'access_token');
      await secureStorage.delete(key: 'refresh_token');
      return null;
    }

    final decoded = jsonDecode(response.body);

    if (decoded is! Map || decoded['access'] == null) {
      return null;
    }

    final newAccessToken = decoded['access'].toString();

    await secureStorage.write(key: 'access_token', value: newAccessToken);

    return newAccessToken;
  }

  // SEND AUTHENTICATED REQUEST

  static Future<http.Response> _sendAuthenticatedRequest(
    String endpoint,
    String method,
    String token, {
    Map<String, dynamic>? data,
  }) async {
    final uri = Uri.parse('$baseUrl$endpoint');

    final headers = {
      'Accept': 'application/json',
      'Authorization': 'Bearer $token',
    };

    if (method == 'POST') {
      headers['Content-Type'] = 'application/json';

      return http.post(uri, headers: headers, body: jsonEncode(data ?? {}));
    }

    return http.get(uri, headers: headers);
  }

  // AUTOMATIC REFRESH AND RETRY

  static Future<dynamic> _authenticatedRequest(
    String endpoint,
    String method, {
    Map<String, dynamic>? data,
  }) async {
    String? token = await secureStorage.read(key: 'access_token');

    if (token == null || token.isEmpty) {
      throw Exception('Please login again.');
    }

    var response = await _sendAuthenticatedRequest(
      endpoint,
      method,
      token,
      data: data,
    );

    if (response.statusCode == 401) {
      token = await _refreshAccessToken();

      if (token == null) {
        throw Exception('Session expired. Please login again.');
      }

      response = await _sendAuthenticatedRequest(
        endpoint,
        method,
        token,
        data: data,
      );
    }

    final dynamic decoded = jsonDecode(response.body);

    if (response.statusCode >= 200 && response.statusCode < 300) {
      return decoded;
    }

    throw Exception(_errorMessage(decoded));
  }

  // AUTHENTICATED POST

  static Future<Map<String, dynamic>> authenticatedPost(
    String endpoint,
    Map<String, dynamic> data,
  ) async {
    final decoded = await _authenticatedRequest(endpoint, 'POST', data: data);

    return _unwrapMap(decoded);
  }
  // SAVE LESSON VIDEO PROGRESS

  static Future<Map<String, dynamic>> saveLessonProgress({
    required int lessonId,
    required double progressPercentage,
    required int lastPositionSeconds,
  }) async {
    return authenticatedPost('progress/', {
      'lesson_id': lessonId,
      'progress_percentage': progressPercentage,
      'last_position_seconds': lastPositionSeconds,
      'device_type': 'mobile',
    });
  }

  // GET COURSES

  static Future<List<dynamic>> getCourses() async {
    final decoded = await _authenticatedRequest('courses/', 'GET');

    if (decoded is List) return decoded;

    if (decoded is Map && decoded['results'] is List) {
      return decoded['results'];
    }

    if (decoded is Map && decoded['data'] is List) {
      return decoded['data'];
    }

    return [];
  }

  // GET COURSE CURRICULUM

  static Future<Map<String, dynamic>> getCourseCurriculum(String slug) async {
    final decoded = await _authenticatedRequest(
      'courses/$slug/curriculum/',
      'GET',
    );

    return _unwrapMap(decoded);
  }

  // GET LESSON VIDEO PLAYBACK URL

  static Future<Map<String, dynamic>> getLessonPlayback(int lessonId) async {
    final decoded = await _authenticatedRequest(
      'lessons/$lessonId/playback/',
      'GET',
    );

    return _unwrapMap(decoded);
  }

  // GET QUIZ DETAILS

  static Future<Map<String, dynamic>> getQuiz(int quizId) async {
    final decoded = await _authenticatedRequest('quizzes/$quizId/', 'GET');

    return _unwrapMap(decoded);
  }

  // GENERATE OR GET COURSE CERTIFICATE

  static Future<Map<String, dynamic>> generateCertificate(
    String courseSlug,
  ) async {
    return authenticatedPost('courses/$courseSlug/certificate/', {});
  }

  // SUBMIT QUIZ ANSWERS

  static Future<Map<String, dynamic>> submitQuiz(
    int quizId,
    List<Map<String, dynamic>> answers,
  ) async {
    return authenticatedPost('quizzes/$quizId/submit/', {'answers': answers});
  }

  // ENROLL IN A FREE COURSE

  static Future<Map<String, dynamic>> enrollFreeCourse(int courseId) async {
    return authenticatedPost('courses/free-enrollment/', {
      'course_id': courseId,
    });
  }

  // CREATE RAZORPAY ORDER

  static Future<Map<String, dynamic>> createPaymentOrder(int courseId) async {
    return authenticatedPost('payments/create-order/', {'course_id': courseId});
  }

  // VERIFY RAZORPAY PAYMENT

  static Future<Map<String, dynamic>> verifyPayment({
    required String orderId,
    required String paymentId,
    required String signature,
  }) async {
    return authenticatedPost('payments/verify/', {
      'razorpay_order_id': orderId,
      'razorpay_payment_id': paymentId,
      'razorpay_signature': signature,
    });
  }
}

// ==========================================
// AUTHENTICATION CHECK
// ==========================================

class AuthGate extends StatelessWidget {
  const AuthGate({super.key});

  @override
  Widget build(BuildContext context) {
    return FutureBuilder<String?>(
      future: secureStorage.read(key: 'access_token'),
      builder: (context, snapshot) {
        if (snapshot.connectionState == ConnectionState.waiting) {
          return const Scaffold(
            body: Center(child: CircularProgressIndicator()),
          );
        }

        if (snapshot.data != null) {
          return const HomeScreen();
        }

        return const LoginScreen();
      },
    );
  }
}

// ==========================================
// LOGIN SCREEN
// ==========================================

class LoginScreen extends StatefulWidget {
  const LoginScreen({super.key});

  @override
  State<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends State<LoginScreen> {
  final _formKey = GlobalKey<FormState>();
  final emailController = TextEditingController();
  final passwordController = TextEditingController();

  bool isLoading = false;
  bool hidePassword = true;

  @override
  void dispose() {
    emailController.dispose();
    passwordController.dispose();
    super.dispose();
  }

  Future<void> login() async {
    if (!_formKey.currentState!.validate()) return;

    setState(() => isLoading = true);

    try {
      final result = await ApiService.post('login/', {
        'email': emailController.text.trim(),
        'password': passwordController.text,
      });

      final accessToken = result['access'];
      final refreshToken = result['refresh'];

      if (accessToken == null || refreshToken == null) {
        throw Exception('Login response does not contain JWT tokens.');
      }

      await secureStorage.write(
        key: 'access_token',
        value: accessToken.toString(),
      );

      await secureStorage.write(
        key: 'refresh_token',
        value: refreshToken.toString(),
      );

      if (!mounted) return;

      final userData = result['user'] is Map
          ? Map<String, dynamic>.from(result['user'])
          : <String, dynamic>{};

      Navigator.pushReplacement(
        context,
        MaterialPageRoute(builder: (_) => HomeScreen(user: userData)),
      );
    } catch (e) {
      if (!mounted) return;

      ScaffoldMessenger.of(context)
          .showSnackBar(SnackBar(content: Text(e.toString())));
    } finally {
      if (mounted) setState(() => isLoading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: SafeArea(
        child: Center(
          child: SingleChildScrollView(
            padding: const EdgeInsets.all(24),
            child: Form(
              key: _formKey,
              child: Column(
                children: [
                  const Icon(Icons.school, size: 75, color: Colors.indigo),
                  const SizedBox(height: 15),
                  const Text(
                    'EdTech Login',
                    style: TextStyle(fontSize: 28, fontWeight: FontWeight.bold),
                  ),
                  const SizedBox(height: 30),
                  TextFormField(
                    controller: emailController,
                    keyboardType: TextInputType.emailAddress,
                    decoration: const InputDecoration(
                      labelText: 'Email',
                      prefixIcon: Icon(Icons.email),
                      border: OutlineInputBorder(),
                    ),
                    validator: (value) {
                      if (value == null || value.trim().isEmpty) {
                        return 'Enter your email';
                      }
                      if (!value.contains('@')) {
                        return 'Enter a valid email';
                      }
                      return null;
                    },
                  ),
                  const SizedBox(height: 18),
                  TextFormField(
                    controller: passwordController,
                    obscureText: hidePassword,
                    decoration: InputDecoration(
                      labelText: 'Password',
                      prefixIcon: const Icon(Icons.lock),
                      border: const OutlineInputBorder(),
                      suffixIcon: IconButton(
                        icon: Icon(
                          hidePassword
                              ? Icons.visibility
                              : Icons.visibility_off,
                        ),
                        onPressed: () {
                          setState(() {
                            hidePassword = !hidePassword;
                          });
                        },
                      ),
                    ),
                    validator: (value) {
                      if (value == null || value.isEmpty) {
                        return 'Enter your password';
                      }
                      return null;
                    },
                  ),
                  const SizedBox(height: 25),
                  SizedBox(
                    width: double.infinity,
                    height: 50,
                    child: ElevatedButton(
                      onPressed: isLoading ? null : login,
                      child: isLoading
                          ? const CircularProgressIndicator()
                          : const Text('Login'),
                    ),
                  ),
                  const SizedBox(height: 15),
                  TextButton(
                    onPressed: () {
                      Navigator.push(
                        context,
                        MaterialPageRoute(
                          builder: (_) => const RegisterScreen(),
                        ),
                      );
                    },
                    child: const Text("Don't have an account? Register"),
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}

// ==========================================
// REGISTRATION SCREEN
// ==========================================

class RegisterScreen extends StatefulWidget {
  const RegisterScreen({super.key});

  @override
  State<RegisterScreen> createState() => _RegisterScreenState();
}

class _RegisterScreenState extends State<RegisterScreen> {
  final _formKey = GlobalKey<FormState>();

  final nameController = TextEditingController();
  final emailController = TextEditingController();
  final mobileController = TextEditingController();
  final passwordController = TextEditingController();

  bool isLoading = false;
  bool hidePassword = true;

  @override
  void dispose() {
    nameController.dispose();
    emailController.dispose();
    mobileController.dispose();
    passwordController.dispose();
    super.dispose();
  }

  Future<void> register() async {
    if (!_formKey.currentState!.validate()) return;

    setState(() => isLoading = true);

    try {
      await ApiService.post('register/', {
        'full_name': nameController.text.trim(),
        'email': emailController.text.trim(),
        'mobile_number': mobileController.text.trim(),
        'password': passwordController.text,
      });

      if (!mounted) return;

      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Registration successful! Please login.')),
      );

      Navigator.pop(context);
    } catch (e) {
      if (!mounted) return;

      ScaffoldMessenger.of(context)
          .showSnackBar(SnackBar(content: Text(e.toString())));
    } finally {
      if (mounted) setState(() => isLoading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Student Registration')),
      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.all(24),
          child: Form(
            key: _formKey,
            child: Column(
              children: [
                TextFormField(
                  controller: nameController,
                  decoration: const InputDecoration(
                    labelText: 'Full Name',
                    prefixIcon: Icon(Icons.person),
                    border: OutlineInputBorder(),
                  ),
                  validator: (value) {
                    if (value == null || value.trim().isEmpty) {
                      return 'Enter your full name';
                    }
                    return null;
                  },
                ),
                const SizedBox(height: 18),
                TextFormField(
                  controller: emailController,
                  keyboardType: TextInputType.emailAddress,
                  decoration: const InputDecoration(
                    labelText: 'Email',
                    prefixIcon: Icon(Icons.email),
                    border: OutlineInputBorder(),
                  ),
                  validator: (value) {
                    if (value == null || !value.contains('@')) {
                      return 'Enter a valid email';
                    }
                    return null;
                  },
                ),
                const SizedBox(height: 18),
                TextFormField(
                  controller: mobileController,
                  keyboardType: TextInputType.phone,
                  decoration: const InputDecoration(
                    labelText: 'Mobile Number',
                    prefixIcon: Icon(Icons.phone),
                    border: OutlineInputBorder(),
                  ),
                  validator: (value) {
                    if (value == null || value.trim().isEmpty) {
                      return 'Enter your mobile number';
                    }
                    return null;
                  },
                ),
                const SizedBox(height: 18),
                TextFormField(
                  controller: passwordController,
                  obscureText: hidePassword,
                  decoration: InputDecoration(
                    labelText: 'Password',
                    prefixIcon: const Icon(Icons.lock),
                    border: const OutlineInputBorder(),
                    suffixIcon: IconButton(
                      icon: Icon(
                        hidePassword ? Icons.visibility : Icons.visibility_off,
                      ),
                      onPressed: () {
                        setState(() {
                          hidePassword = !hidePassword;
                        });
                      },
                    ),
                  ),
                  validator: (value) {
                    if (value == null || value.length < 8) {
                      return 'Password must contain at least 8 characters';
                    }
                    return null;
                  },
                ),
                const SizedBox(height: 25),
                SizedBox(
                  width: double.infinity,
                  height: 50,
                  child: ElevatedButton(
                    onPressed: isLoading ? null : register,
                    child: isLoading
                        ? const CircularProgressIndicator()
                        : const Text('Create Account'),
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

// ==========================================
// COURSE DETAILS SCREEN
// ==========================================

class CourseDetailsScreen extends StatefulWidget {
  final Map<String, dynamic> course;

  const CourseDetailsScreen({super.key, required this.course});

  @override
  State<CourseDetailsScreen> createState() => _CourseDetailsScreenState();
}

class _CourseDetailsScreenState extends State<CourseDetailsScreen> {
  late Future<Map<String, dynamic>> curriculumFuture;

  bool isEnrolling = false;
  bool isEnrolled = false;

  bool get isFreeCourse {
    final value = widget.course['is_free'];
    return value == true ||
        value == 1 ||
        value.toString().toLowerCase() == 'true';
  }

  // OPEN COURSE QUIZ

  void openQuiz(int quizId) {
    Navigator.push(
      context,
      MaterialPageRoute(builder: (_) => QuizScreen(quizId: quizId)),
    );
  }

  Future<void> enrollInFreeCourse() async {
    if (isEnrolling || isEnrolled) return;

    final courseId = int.tryParse(widget.course['id']?.toString() ?? '');

    if (courseId == null) {
      ScaffoldMessenger.of(context)
          .showSnackBar(const SnackBar(content: Text('Invalid course ID.')));
      return;
    }

    setState(() => isEnrolling = true);

    try {
      final result = await ApiService.enrollFreeCourse(courseId);

      if (!mounted) return;

      setState(() {
        isEnrolled = true;
      });

      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(
            result['message']?.toString() ?? 'You are enrolled in this course.',
          ),
        ),
      );
    } catch (e) {
      if (!mounted) return;

      ScaffoldMessenger.of(context)
          .showSnackBar(SnackBar(content: Text('Free enrollment failed: $e')));
    } finally {
      if (mounted) {
        setState(() => isEnrolling = false);
      }
    }
  }

  @override
  void initState() {
    super.initState();

    final slug = widget.course['slug']?.toString() ?? '';
    curriculumFuture = ApiService.getCourseCurriculum(slug);
  }

  // OPEN LESSON AND FETCH BUNNY PLAYBACK URL

  Future<void> openLesson(Map<String, dynamic> lesson) async {
    final lessonId = int.tryParse(lesson['id']?.toString() ?? '');

    if (lessonId == null) {
      ScaffoldMessenger.of(context)
          .showSnackBar(const SnackBar(content: Text('Invalid lesson ID.')));
      return;
    }

    try {
      final playback = await ApiService.getLessonPlayback(lessonId);

      final embedUrl = playback['embed_url']?.toString();

      if (embedUrl == null || embedUrl.isEmpty) {
        throw Exception('Video playback URL not found.');
      }

      if (!mounted) return;

      Navigator.push(
        context,
        MaterialPageRoute(
          builder: (_) => BunnyVideoPlayerScreen(
            title:
                playback['lesson_title']?.toString() ??
                lesson['title']?.toString() ??
                'Video Lesson',
            embedUrl: embedUrl,
            lessonId: lessonId,
          ),
        ),
      );
    } catch (e) {
      if (!mounted) return;

      ScaffoldMessenger.of(context)
          .showSnackBar(SnackBar(content: Text(e.toString())));
    }
  }

  @override
  Widget build(BuildContext context) {
    final title = widget.course['title']?.toString() ?? 'Course Details';

    final description =
        widget.course['description']?.toString() ??
        'No course description available.';

    return Scaffold(
      appBar: AppBar(title: const Text('Course Details')),
      body: FutureBuilder<Map<String, dynamic>>(
        future: curriculumFuture,
        builder: (context, snapshot) {
          if (snapshot.connectionState == ConnectionState.waiting) {
            return const Center(child: CircularProgressIndicator());
          }

          if (snapshot.hasError) {
            return Center(
              child: Padding(
                padding: const EdgeInsets.all(20),
                child: Column(
                  mainAxisAlignment: MainAxisAlignment.center,
                  children: [
                    const Icon(
                      Icons.error_outline,
                      size: 50,
                      color: Colors.red,
                    ),
                    const SizedBox(height: 12),
                    Text(
                      snapshot.error.toString(),
                      textAlign: TextAlign.center,
                    ),
                    const SizedBox(height: 15),
                    ElevatedButton(
                      onPressed: () {
                        setState(() {
                          final slug = widget.course['slug']?.toString() ?? '';
                          curriculumFuture = ApiService.getCourseCurriculum(
                            slug,
                          );
                        });
                      },
                      child: const Text('Retry'),
                    ),
                  ],
                ),
              ),
            );
          }

          final curriculum = snapshot.data ?? {};
          final modules = curriculum['modules'] is List
              ? curriculum['modules'] as List
              : [];

          final quizzes = curriculum['quizzes'] is List
              ? curriculum['quizzes'] as List
              : [];

          return ListView(
            padding: const EdgeInsets.all(20),
            children: [
              const Icon(Icons.menu_book, size: 65, color: Colors.indigo),
              const SizedBox(height: 12),
              Text(
                title,
                textAlign: TextAlign.center,
                style: const TextStyle(
                  fontSize: 25,
                  fontWeight: FontWeight.bold,
                ),
              ),
              const SizedBox(height: 12),
              Text(description, style: const TextStyle(fontSize: 16)),

              // COURSE QUIZZES
              if (quizzes.isNotEmpty) ...[
                const SizedBox(height: 18),
                const Text(
                  'Course Quizzes',
                  style: TextStyle(fontSize: 20, fontWeight: FontWeight.bold),
                ),
                const SizedBox(height: 10),
                ...quizzes.map((quizItem) {
                  final quiz = Map<String, dynamic>.from(quizItem as Map);
                  final quizId = int.tryParse(quiz['id']?.toString() ?? '');
                  if (quizId == null) {
                    return const SizedBox.shrink();
                  }
                  return Padding(
                    padding: const EdgeInsets.only(bottom: 10),
                    child: SizedBox(
                      width: double.infinity,
                      child: ElevatedButton.icon(
                        onPressed: () => openQuiz(quizId),
                        icon: const Icon(Icons.quiz),
                        label: Text('Take ${quiz['title'] ?? 'Quiz'}'),
                      ),
                    ),
                  );
                }),
              ],
              if ((widget.course['slug']?.toString() ?? '').isNotEmpty) ...[
                const SizedBox(height: 18),
                SizedBox(
                  width: double.infinity,
                  child: ElevatedButton.icon(
                    onPressed: () {
                      Navigator.push(
                        context,
                        MaterialPageRoute(
                          builder: (_) => CertificateScreen(
                            courseSlug: widget.course['slug'].toString(),
                          ),
                        ),
                      );
                    },
                    icon: const Icon(Icons.workspace_premium),
                    label: const Text('View / Generate Certificate'),
                  ),
                ),
              ],
              if (isFreeCourse) ...[
                const SizedBox(height: 18),
                SizedBox(
                  width: double.infinity,
                  child: ElevatedButton.icon(
                    onPressed: (isEnrolling || isEnrolled)
                        ? null
                        : enrollInFreeCourse,
                    icon: isEnrolling
                        ? const SizedBox(
                            width: 18,
                            height: 18,
                            child: CircularProgressIndicator(strokeWidth: 2),
                          )
                        : Icon(isEnrolled ? Icons.check_circle : Icons.school),
                    label: Text(
                      isEnrolling
                          ? 'Enrolling...'
                          : isEnrolled
                          ? 'Enrolled'
                          : 'Enroll for Free',
                    ),
                  ),
                ),
              ],
              const SizedBox(height: 25),
              const Text(
                'Course Curriculum',
                style: TextStyle(fontSize: 21, fontWeight: FontWeight.bold),
              ),
              const SizedBox(height: 12),
              if (modules.isEmpty)
                const Text('No modules available for this course.'),
              ...modules.asMap().entries.map((entry) {
                final index = entry.key;
                final module = Map<String, dynamic>.from(entry.value as Map);

                final lessons = module['lessons'] is List
                    ? module['lessons'] as List
                    : [];

                return Card(
                  margin: const EdgeInsets.only(bottom: 12),
                  child: ExpansionTile(
                    leading: CircleAvatar(child: Text('${index + 1}')),
                    title: Text(
                      module['title']?.toString() ?? 'Module',
                      style: const TextStyle(fontWeight: FontWeight.bold),
                    ),
                    subtitle: Text('${lessons.length} Lessons'),
                    children: [
                      if (lessons.isEmpty)
                        const Padding(
                          padding: EdgeInsets.all(12),
                          child: Text('No lessons available.'),
                        ),
                      ...lessons.asMap().entries.map((lessonEntry) {
                        final lesson = Map<String, dynamic>.from(
                          lessonEntry.value as Map,
                        );

                        return ListTile(
                          leading: const Icon(
                            Icons.play_circle_outline,
                            color: Colors.indigo,
                          ),
                          title: Text(lesson['title']?.toString() ?? 'Lesson'),
                          subtitle: Text(
                            lesson['content_type']?.toString() ?? '',
                          ),
                          onTap: () => openLesson(lesson),
                        );
                      }),
                    ],
                  ),
                );
              }),
            ],
          );
        },
      ),
    );
  }
}

// ==========================================
// QUIZ SCREEN
// ==========================================

class QuizScreen extends StatefulWidget {
  final int quizId;

  const QuizScreen({super.key, required this.quizId});

  @override
  State<QuizScreen> createState() => _QuizScreenState();
}

class _QuizScreenState extends State<QuizScreen> {
  late Future<Map<String, dynamic>> quizFuture;

  final Map<int, int> selectedAnswers = {};

  bool isSubmitting = false;
  bool isSubmitted = false;

  Map<String, dynamic>? submissionResult;

  @override
  void initState() {
    super.initState();
    quizFuture = ApiService.getQuiz(widget.quizId);
  }

  // SUBMIT QUIZ

  Future<void> submitQuiz(List<dynamic> questions) async {
    if (isSubmitting || isSubmitted) return;

    if (selectedAnswers.length != questions.length) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Please answer all questions before submitting.'),
        ),
      );
      return;
    }

    final List<Map<String, dynamic>> answers = [];

    for (final item in questions) {
      final question = Map<String, dynamic>.from(item as Map);
      final questionId = int.tryParse(question['id'].toString());

      if (questionId == null || selectedAnswers[questionId] == null) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Please answer all questions.')),
        );
        return;
      }

      answers.add({
        'question_id': questionId,
        'option_id': selectedAnswers[questionId],
      });
    }

    setState(() => isSubmitting = true);

    try {
      final result = await ApiService.submitQuiz(widget.quizId, answers);

      if (!mounted) return;

      setState(() {
        submissionResult = result;
        isSubmitted = true;
      });
    } catch (e) {
      if (!mounted) return;

      ScaffoldMessenger.of(context)
          .showSnackBar(SnackBar(content: Text('Quiz submission failed: $e')));
    } finally {
      if (mounted) {
        setState(() => isSubmitting = false);
      }
    }
  }

  // RESULT VIEW

  Widget buildResult() {
    final result = submissionResult ?? {};

    final passed = result['is_passed'] == true;
    final score = result['score']?.toString() ?? '0';
    final totalMarks = result['total_marks']?.toString() ?? '0';
    final attempt = result['attempt_number']?.toString() ?? '-';

    return Center(
      child: SingleChildScrollView(
        padding: const EdgeInsets.all(24),
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            Icon(
              passed ? Icons.emoji_events : Icons.info_outline,
              size: 85,
              color: passed ? Colors.green : Colors.orange,
            ),
            const SizedBox(height: 20),
            Text(
              passed ? 'Congratulations!' : 'Quiz Completed',
              style: const TextStyle(fontSize: 25, fontWeight: FontWeight.bold),
            ),
            const SizedBox(height: 12),
            Text(
              passed
                  ? 'You passed the quiz.'
                  : 'You did not pass this attempt.',
              textAlign: TextAlign.center,
              style: const TextStyle(fontSize: 16),
            ),
            const SizedBox(height: 25),
            Card(
              child: Padding(
                padding: const EdgeInsets.all(20),
                child: Column(
                  children: [
                    const Text('Your Score', style: TextStyle(fontSize: 17)),
                    const SizedBox(height: 8),
                    Text(
                      '$score / $totalMarks',
                      style: const TextStyle(
                        fontSize: 30,
                        fontWeight: FontWeight.bold,
                        color: Colors.indigo,
                      ),
                    ),
                    const SizedBox(height: 12),
                    Text('Attempt number: $attempt'),
                  ],
                ),
              ),
            ),
            const SizedBox(height: 20),
            SizedBox(
              width: double.infinity,
              child: ElevatedButton(
                onPressed: () {
                  Navigator.pop(context);
                },
                child: const Text('Back to Course'),
              ),
            ),
          ],
        ),
      ),
    );
  }

  // BUILD QUIZ

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Python Basics Quiz')),
      body: isSubmitted
          ? buildResult()
          : FutureBuilder<Map<String, dynamic>>(
              future: quizFuture,
              builder: (context, snapshot) {
                if (snapshot.connectionState == ConnectionState.waiting) {
                  return const Center(child: CircularProgressIndicator());
                }

                if (snapshot.hasError) {
                  return Center(
                    child: Padding(
                      padding: const EdgeInsets.all(20),
                      child: Column(
                        mainAxisAlignment: MainAxisAlignment.center,
                        children: [
                          const Icon(
                            Icons.error_outline,
                            size: 50,
                            color: Colors.red,
                          ),
                          const SizedBox(height: 12),
                          Text(
                            snapshot.error.toString(),
                            textAlign: TextAlign.center,
                          ),
                          const SizedBox(height: 15),
                          ElevatedButton(
                            onPressed: () {
                              setState(() {
                                quizFuture = ApiService.getQuiz(widget.quizId);
                              });
                            },
                            child: const Text('Retry'),
                          ),
                        ],
                      ),
                    ),
                  );
                }

                final quiz = snapshot.data ?? {};
                final questions = quiz['questions'] is List
                    ? quiz['questions'] as List
                    : [];

                if (questions.isEmpty) {
                  return const Center(child: Text('No questions available.'));
                }

                return ListView(
                  padding: const EdgeInsets.all(16),
                  children: [
                    Text(
                      quiz['title']?.toString() ?? 'Quiz',
                      style: const TextStyle(
                        fontSize: 24,
                        fontWeight: FontWeight.bold,
                      ),
                    ),
                    if ((quiz['description']?.toString() ?? '').isNotEmpty) ...[
                      const SizedBox(height: 8),
                      Text(
                        quiz['description'].toString(),
                        style: const TextStyle(fontSize: 15),
                      ),
                    ],
                    const SizedBox(height: 12),
                    Card(
                      child: Padding(
                        padding: const EdgeInsets.all(14),
                        child: Row(
                          mainAxisAlignment: MainAxisAlignment.spaceBetween,
                          children: [
                            Text('Questions: ${questions.length}'),
                            Text('Total marks: ${quiz['total_marks'] ?? '-'}'),
                          ],
                        ),
                      ),
                    ),
                    const SizedBox(height: 12),
                    ...questions.asMap().entries.map((entry) {
                      final index = entry.key;

                      final question = Map<String, dynamic>.from(
                        entry.value as Map,
                      );

                      final questionId = int.tryParse(
                        question['id'].toString(),
                      );

                      final options = question['options'] is List
                          ? question['options'] as List
                          : [];

                      return Card(
                        margin: const EdgeInsets.only(bottom: 16),
                        child: Padding(
                          padding: const EdgeInsets.all(14),
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text(
                                'Question ${index + 1}',
                                style: const TextStyle(
                                  fontWeight: FontWeight.bold,
                                  color: Colors.indigo,
                                ),
                              ),
                              const SizedBox(height: 10),
                              Text(
                                question['question_text']?.toString() ??
                                    'Question',
                                style: const TextStyle(
                                  fontSize: 17,
                                  fontWeight: FontWeight.w600,
                                ),
                              ),
                              const SizedBox(height: 8),
                              Text('Marks: ${question['marks'] ?? '-'}'),
                              const SizedBox(height: 8),

                              // ONE RADIO GROUP PER QUESTION
                              if (questionId != null)
                                RadioGroup<int>(
                                  groupValue: selectedAnswers[questionId],

                                  // IMPORTANT:
                                  // onChanged callback must not be null.
                                  onChanged: (int? value) {
                                    if (isSubmitting || value == null) {
                                      return;
                                    }

                                    setState(() {
                                      selectedAnswers[questionId] = value;
                                    });
                                  },

                                  child: Column(
                                    children: options.map((optionItem) {
                                      final option = Map<String, dynamic>.from(
                                        optionItem as Map,
                                      );

                                      final optionId = int.tryParse(
                                        option['id'].toString(),
                                      );

                                      if (optionId == null) {
                                        return const SizedBox.shrink();
                                      }

                                      return RadioListTile<int>(
                                        value: optionId,
                                        enabled: !isSubmitting,
                                        title: Text(
                                          option['option_text']?.toString() ??
                                              '',
                                        ),
                                      );
                                    }).toList(),
                                  ),
                                ),
                            ],
                          ),
                        ),
                      );
                    }),
                    const SizedBox(height: 10),
                    SizedBox(
                      width: double.infinity,
                      height: 50,
                      child: ElevatedButton.icon(
                        onPressed: isSubmitting
                            ? null
                            : () => submitQuiz(questions),
                        icon: isSubmitting
                            ? const SizedBox(
                                width: 18,
                                height: 18,
                                child: CircularProgressIndicator(
                                  strokeWidth: 2,
                                ),
                              )
                            : const Icon(Icons.send),
                        label: Text(
                          isSubmitting ? 'Submitting...' : 'Submit Quiz',
                        ),
                      ),
                    ),
                    const SizedBox(height: 20),
                  ],
                );
              },
            ),
    );
  }
}

// ==========================================
// BUNNY VIDEO PLAYER SCREEN
// ==========================================

class BunnyVideoPlayerScreen extends StatefulWidget {
  final String title;
  final String embedUrl;
  final int lessonId;

  const BunnyVideoPlayerScreen({
    super.key,
    required this.title,
    required this.embedUrl,
    required this.lessonId,
  });

  @override
  State<BunnyVideoPlayerScreen> createState() => _BunnyVideoPlayerScreenState();
}

class _BunnyVideoPlayerScreenState extends State<BunnyVideoPlayerScreen> {
  late final WebViewController controller;

  bool isLoading = true;
  String? loadingError;

  @override
  void initState() {
    super.initState();

    final safeEmbedUrl = widget.embedUrl
        .replaceAll('&', '&amp;')
        .replaceAll('"', '&quot;')
        .replaceAll('<', '&lt;')
        .replaceAll('>', '&gt;');

    controller = WebViewController()
      ..setJavaScriptMode(JavaScriptMode.unrestricted)
      ..addJavaScriptChannel(
        'ProgressChannel',
        onMessageReceived: (JavaScriptMessage message) async {
          try {
            final data = jsonDecode(message.message);

            final progress = (data['progress'] as num).toDouble();

            final seconds = (data['seconds'] as num).round();

            await ApiService.saveLessonProgress(
              lessonId: widget.lessonId,
              progressPercentage: progress,
              lastPositionSeconds: seconds,
            );
          } catch (e) {
            debugPrint('Progress save error: $e');
          }
        },
      )
      ..setNavigationDelegate(
        NavigationDelegate(
          onPageFinished: (url) {
            if (mounted) {
              setState(() {
                isLoading = false;
              });
            }
          },
          onWebResourceError: (error) {
            if (mounted && error.isForMainFrame == true) {
              setState(() {
                isLoading = false;
                loadingError = error.description;
              });
            }
          },
        ),
      )
      ..loadHtmlString('''
<!DOCTYPE html>
<html>
<head>
<meta name="viewport" content="width=device-width, initial-scale=1.0">

<script src="https://assets.mediadelivery.net/playerjs/player-0.1.0.min.js"></script>

<style>
html, body {
  margin: 0;
  padding: 0;
  background: black;
  width: 100%;
  height: 100%;
  overflow: hidden;
}

iframe {
  width: 100%;
  height: 100%;
  border: 0;
}
</style>
</head>

<body>

<iframe
  id="bunny-player"
  src="$safeEmbedUrl"
  allow="autoplay; encrypted-media; picture-in-picture; fullscreen"
  allowfullscreen>
</iframe>

<script>
var lastSent = 0;
var videoDuration = 0;
var player = null;

function sendProgress(progress, seconds) {
  ProgressChannel.postMessage(JSON.stringify({
    progress: progress,
    seconds: seconds
  }));
}

window.addEventListener('load', function() {
  var iframe = document.getElementById('bunny-player');

  try {
    player = new playerjs.Player(iframe);

    player.on('ready', function() {
      console.log('Bunny player ready');
    });

    player.on('timeupdate', function(timingData) {
      try {
        var data = typeof timingData === 'string'
          ? JSON.parse(timingData)
          : timingData;

        var seconds = Number(data.seconds);
        var duration = Number(data.duration);

        if (!duration || !isFinite(duration)) {
          return;
        }

        videoDuration = duration;

        var progress = Math.min(
          99.9,
          Math.max(0, (seconds / duration) * 100)
        );

        if (Date.now() - lastSent >= 5000) {
          lastSent = Date.now();

          sendProgress(
            progress,
            Math.floor(seconds)
          );
        }
      } catch (e) {
        console.log('Progress tracking error:', e);
      }
    });

    player.on('ended', function() {
      sendProgress(
        100,
        Math.floor(videoDuration)
      );
    });

  } catch (e) {
    console.log('Player initialization error:', e);
  }
});
</script>

</body>
</html>
''');
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: Text(widget.title)),
      body: Stack(
        children: [
          Positioned.fill(child: WebViewWidget(controller: controller)),

          if (isLoading) const Center(child: CircularProgressIndicator()),

          if (loadingError != null)
            Center(
              child: Padding(
                padding: const EdgeInsets.all(20),
                child: Column(
                  mainAxisAlignment: MainAxisAlignment.center,
                  children: [
                    const Icon(
                      Icons.error_outline,
                      size: 55,
                      color: Colors.red,
                    ),
                    const SizedBox(height: 12),
                    Text(loadingError!, textAlign: TextAlign.center),
                    const SizedBox(height: 15),
                    ElevatedButton(
                      onPressed: () {
                        setState(() {
                          isLoading = true;
                          loadingError = null;
                        });

                        controller.reload();
                      },
                      child: const Text('Retry'),
                    ),
                  ],
                ),
              ),
            ),
        ],
      ),
    );
  }
}

// ==========================================
// HOME SCREEN
// ==========================================

class HomeScreen extends StatefulWidget {
  final Map<String, dynamic>? user;

  const HomeScreen({super.key, this.user});

  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  late Future<List<dynamic>> coursesFuture;
  late Razorpay razorpay;

  bool isPaymentProcessing = false;
  String? currentOrderId;

  @override
  void initState() {
    super.initState();

    coursesFuture = ApiService.getCourses();

    razorpay = Razorpay();

    razorpay.on(Razorpay.EVENT_PAYMENT_SUCCESS, handlePaymentSuccess);

    razorpay.on(Razorpay.EVENT_PAYMENT_ERROR, handlePaymentError);

    razorpay.on(Razorpay.EVENT_EXTERNAL_WALLET, handleExternalWallet);
  }

  // OPEN COURSE DETAILS

  void openCourseDetails(Map<String, dynamic> course) {
    Navigator.push(
      context,
      MaterialPageRoute(builder: (_) => CourseDetailsScreen(course: course)),
    );
  }

  // START RAZORPAY PAYMENT

  Future<void> startPayment(Map<String, dynamic> course) async {
    if (isPaymentProcessing) return;

    final courseId = int.tryParse(course['id']?.toString() ?? '');

    if (courseId == null) {
      ScaffoldMessenger.of(context)
          .showSnackBar(const SnackBar(content: Text('Invalid course ID.')));

      return;
    }

    setState(() {
      isPaymentProcessing = true;
    });

    try {
      final order = await ApiService.createPaymentOrder(courseId);

      final orderId = order['order_id']?.toString();

      final keyId = order['key_id']?.toString();

      final amount = int.tryParse(order['amount']?.toString() ?? '');

      final currency = order['currency']?.toString() ?? 'INR';

      if (orderId == null ||
          orderId.isEmpty ||
          keyId == null ||
          keyId.isEmpty ||
          amount == null) {
        throw Exception('Invalid Razorpay order response.');
      }

      currentOrderId = orderId;

      final options = {
        'key': keyId,
        'amount': amount,
        'currency': currency,
        'name': 'EdTech App',
        'description': course['title']?.toString() ?? 'Course Payment',
        'order_id': orderId,
        'prefill': {'email': widget.user?['email']?.toString() ?? ''},
        'theme': {'color': '#3949AB'},
      };

      razorpay.open(options);
    } catch (e) {
      currentOrderId = null;

      if (!mounted) return;

      setState(() {
        isPaymentProcessing = false;
      });

      ScaffoldMessenger.of(context)
          .showSnackBar(SnackBar(content: Text('Unable to start payment: $e')));
    }
  }

  // PAYMENT SUCCESS

  Future<void> handlePaymentSuccess(PaymentSuccessResponse response) async {
    final paymentId = response.paymentId;
    final signature = response.signature;

    final orderId = response.orderId ?? currentOrderId;

    if (paymentId == null ||
        paymentId.isEmpty ||
        signature == null ||
        signature.isEmpty ||
        orderId == null ||
        orderId.isEmpty) {
      finishPayment('Payment details are incomplete.');

      return;
    }

    try {
      final result = await ApiService.verifyPayment(
        orderId: orderId,
        paymentId: paymentId,
        signature: signature,
      );

      if (!mounted) return;

      setState(() {
        isPaymentProcessing = false;
        currentOrderId = null;
        coursesFuture = ApiService.getCourses();
      });

      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(
            result['message']?.toString() ?? 'Payment verified successfully!',
          ),
        ),
      );
    } catch (e) {
      finishPayment('Payment verification failed: $e');
    }
  }

  // PAYMENT FAILURE

  void handlePaymentError(PaymentFailureResponse response) {
    finishPayment(response.message ?? 'Payment failed or was cancelled.');
  }

  // EXTERNAL WALLET

  void handleExternalWallet(ExternalWalletResponse response) {
    if (!mounted) return;

    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text(
          'External wallet selected: '
          '${response.walletName ?? 'Wallet'}',
        ),
      ),
    );
  }

  // FINISH PAYMENT

  void finishPayment(String message) {
    currentOrderId = null;

    if (!mounted) return;

    setState(() {
      isPaymentProcessing = false;
    });

    ScaffoldMessenger.of(context)
        .showSnackBar(SnackBar(content: Text(message)));
  }

  // LOGOUT

  Future<void> logout() async {
    await secureStorage.delete(key: 'access_token');

    await secureStorage.delete(key: 'refresh_token');

    if (!mounted) return;

    Navigator.pushAndRemoveUntil(
      context,
      MaterialPageRoute(builder: (_) => const LoginScreen()),
      (route) => false,
    );
  }

  // CHECK FREE COURSE

  bool isFreeCourse(Map<String, dynamic> course) {
    final value = course['is_free'];

    return value == true ||
        value == 1 ||
        value.toString().toLowerCase() == 'true';
  }

  // DISPOSE

  @override
  void dispose() {
    razorpay.clear();
    super.dispose();
  }

  // DASHBOARD UI

  @override
  Widget build(BuildContext context) {
    final user = widget.user ?? {};

    return Scaffold(
      appBar: AppBar(
        title: const Text('EdTech Dashboard'),
        actions: [
          IconButton(
            onPressed: logout,
            icon: const Icon(Icons.logout),
            tooltip: 'Logout',
          ),
        ],
      ),

      body: Padding(
        padding: const EdgeInsets.all(20),

        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              'Welcome, '
              '${user['full_name'] ?? 'Student'}!',
              style: const TextStyle(fontSize: 23, fontWeight: FontWeight.bold),
            ),

            const SizedBox(height: 8),

            Text(user['email']?.toString() ?? ''),

            const SizedBox(height: 25),

            const Text(
              'Available Courses',
              style: TextStyle(fontSize: 20, fontWeight: FontWeight.bold),
            ),

            const SizedBox(height: 12),

            Expanded(
              child: FutureBuilder<List<dynamic>>(
                future: coursesFuture,

                builder: (context, snapshot) {
                  if (snapshot.connectionState == ConnectionState.waiting) {
                    return const Center(child: CircularProgressIndicator());
                  }

                  if (snapshot.hasError) {
                    return Center(
                      child: Column(
                        mainAxisAlignment: MainAxisAlignment.center,
                        children: [
                          Text(snapshot.error.toString()),

                          const SizedBox(height: 12),

                          ElevatedButton(
                            onPressed: () {
                              setState(() {
                                coursesFuture = ApiService.getCourses();
                              });
                            },
                            child: const Text('Retry'),
                          ),
                        ],
                      ),
                    );
                  }

                  final courses = snapshot.data ?? [];

                  if (courses.isEmpty) {
                    return const Center(child: Text('No courses available.'));
                  }

                  return ListView.builder(
                    itemCount: courses.length,

                    itemBuilder: (context, index) {
                      final course = Map<String, dynamic>.from(
                        courses[index] as Map,
                      );

                      final free = isFreeCourse(course);

                      final price = course['price']?.toString() ?? '';

                      final currency = course['currency']?.toString() ?? 'INR';

                      return Card(
                        margin: const EdgeInsets.only(bottom: 12),

                        child: ListTile(
                          contentPadding: const EdgeInsets.all(12),

                          onTap: () {
                            openCourseDetails(course);
                          },

                          leading: const Icon(
                            Icons.play_circle_fill,
                            color: Colors.indigo,
                            size: 35,
                          ),

                          title: Text(
                            course['title']?.toString() ?? 'Untitled Course',
                          ),

                          subtitle: Padding(
                            padding: const EdgeInsets.only(top: 6),

                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Text(
                                  course['category_name']?.toString() ??
                                      'EdTech Course',
                                ),

                                const SizedBox(height: 5),

                                Text(
                                  free ? 'Free Course' : '$currency $price',
                                  style: const TextStyle(
                                    fontWeight: FontWeight.bold,
                                  ),
                                ),

                                const SizedBox(height: 5),

                                const Text(
                                  'Tap to view course details',
                                  style: TextStyle(
                                    color: Colors.indigo,
                                    fontSize: 12,
                                  ),
                                ),
                              ],
                            ),
                          ),

                          trailing: free
                              ? const Text(
                                  'FREE',
                                  style: TextStyle(
                                    color: Colors.green,
                                    fontWeight: FontWeight.bold,
                                  ),
                                )
                              : ElevatedButton(
                                  onPressed: isPaymentProcessing
                                      ? null
                                      : () {
                                          startPayment(course);
                                        },

                                  child: isPaymentProcessing
                                      ? const SizedBox(
                                          width: 18,
                                          height: 18,
                                          child: CircularProgressIndicator(
                                            strokeWidth: 2,
                                          ),
                                        )
                                      : const Text('Buy Now'),
                                ),
                        ),
                      );
                    },
                  );
                },
              ),
            ),
          ],
        ),
      ),
    );
  }
}

// ==========================================
// CERTIFICATE SCREEN
// ==========================================

class CertificateScreen extends StatefulWidget {
  final String courseSlug;

  const CertificateScreen({super.key, required this.courseSlug});

  @override
  State<CertificateScreen> createState() => _CertificateScreenState();
}

class _CertificateScreenState extends State<CertificateScreen> {
  bool isLoading = false;

  Map<String, dynamic>? certificate;

  String? errorMessage;

  // GENERATE CERTIFICATE

  Future<void> generateCertificate() async {
    setState(() {
      isLoading = true;
      errorMessage = null;
    });

    try {
      final result = await ApiService.generateCertificate(widget.courseSlug);

      if (!mounted) return;

      setState(() {
        certificate = result;
      });
    } catch (e) {
      if (!mounted) return;

      setState(() {
        errorMessage = e.toString();
      });
    } finally {
      if (mounted) {
        setState(() {
          isLoading = false;
        });
      }
    }
  }

  // CERTIFICATE UI

  @override
  Widget build(BuildContext context) {
    final certificateUrl = certificate?['certificate_url']?.toString() ?? '';

    return Scaffold(
      appBar: AppBar(title: const Text('Course Certificate')),

      body: Padding(
        padding: const EdgeInsets.all(20),

        child: Center(
          child: SingleChildScrollView(
            child: Column(
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                const Icon(
                  Icons.workspace_premium,
                  size: 90,
                  color: Colors.amber,
                ),

                const SizedBox(height: 20),

                const Text(
                  'Your Course Certificate',
                  style: TextStyle(fontSize: 23, fontWeight: FontWeight.bold),
                ),

                const SizedBox(height: 20),

                if (certificate == null)
                  SizedBox(
                    width: double.infinity,
                    child: ElevatedButton(
                      onPressed: isLoading ? null : generateCertificate,

                      child: isLoading
                          ? const SizedBox(
                              width: 22,
                              height: 22,
                              child: CircularProgressIndicator(strokeWidth: 2),
                            )
                          : const Text('Generate Certificate'),
                    ),
                  ),

                if (errorMessage != null) ...[
                  const SizedBox(height: 15),

                  Text(
                    errorMessage!,
                    textAlign: TextAlign.center,
                    style: const TextStyle(color: Colors.red),
                  ),

                  const SizedBox(height: 12),

                  ElevatedButton(
                    onPressed: isLoading ? null : generateCertificate,
                    child: const Text('Try Again'),
                  ),
                ],

                if (certificate != null) ...[
                  const SizedBox(height: 15),

                  const Icon(Icons.check_circle, color: Colors.green, size: 45),

                  const SizedBox(height: 12),

                  const Text(
                    'Certificate generated successfully!',
                    textAlign: TextAlign.center,
                    style: TextStyle(
                      fontWeight: FontWeight.bold,
                      color: Colors.green,
                    ),
                  ),

                  const SizedBox(height: 20),

                  Card(
                    child: Padding(
                      padding: const EdgeInsets.all(16),

                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            'Certificate Number: '
                            '${certificate!['certificate_number'] ?? ''}',
                          ),

                          const SizedBox(height: 10),

                          Text(
                            'Status: '
                            '${certificate!['status'] ?? ''}',
                          ),

                          const SizedBox(height: 10),

                          Text(
                            'Verification Code: '
                            '${certificate!['verification_code'] ?? ''}',
                          ),

                          const SizedBox(height: 10),

                          const Text(
                            'Certificate URL:',
                            style: TextStyle(fontWeight: FontWeight.bold),
                          ),

                          const SizedBox(height: 5),

                          SelectableText(
                            certificateUrl.isEmpty
                                ? 'URL not available'
                                : certificateUrl,
                          ),
                        ],
                      ),
                    ),
                  ),
                ],
              ],
            ),
          ),
        ),
      ),
    );
  }
}
