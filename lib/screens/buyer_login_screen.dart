import 'package:flutter/material.dart';

import '../services/kisan_api_service.dart';
import '../widgets/server_config_dialog.dart';
import 'buyer_registration_screen.dart';
import 'verification_status_screen.dart';

class BuyerLoginScreen extends StatefulWidget {
  const BuyerLoginScreen({super.key});

  @override
  State<BuyerLoginScreen> createState() =>
      _BuyerLoginScreenState();
}

class _BuyerLoginScreenState
    extends State<BuyerLoginScreen> {
  final _formKey = GlobalKey<FormState>();

  final _usernameController =
      TextEditingController();

  final _passwordController =
      TextEditingController();

  bool _loading = false;
  bool _hidePassword = true;

  static const Color orange =
      Color(0xFFFF9800);

  @override
  void dispose() {
    _usernameController.dispose();
    _passwordController.dispose();
    super.dispose();
  }

  Future<void> _loginBuyer() async {
    if (!_formKey.currentState!.validate()) {
      return;
    }

    final rawInput = _usernameController.text.trim();
    final password = _passwordController.text;

    if (rawInput.length < 10) {
      _showMessage('Enter a valid 10-digit mobile number.');
      return;
    }

    setState(() {
      _loading = true;
    });

    try {
      final result = await KisanApiService.instance.loginWithPasswordOrRecoverFirebase(
        phone: rawInput,
        password: password,
        role: 'buyer',
      );

      if (!mounted) return;
      if (result['offline'] == true) {
        _showInfo('Cloud server offline — exploring with your saved account in sample mode.');
      } else if (result['migrated'] == true) {
        _showInfo('Existing account synced to KisanAI cloud server.');
      }

      if (!mounted) return;
      await VerificationStatusScreen.navigateAfterAuth(
        context,
        fallbackRole: 'buyer',
      );
    } on KisanApiException catch (e) {
      _showMessage(e.message);
    } catch (e) {
      _showMessage(
        e.toString().replaceFirst('Exception: ', ''),
      );
    } finally {
      if (mounted) {
        setState(() {
          _loading = false;
        });
      }
    }
  }

  Future<void> _quickDemoBuyerLogin() async {
    setState(() => _loading = true);
    try {
      final result = await KisanApiService.instance.exploreWithoutLogin(
        role: 'buyer',
        phone: '9876543211',
        name: 'Demo Retail Buyer',
      );
      if (!mounted) return;
      if (result['offline'] == true) {
        _showInfo('Exploring Buyer Marketplace in sample preview (cloud server offline).');
      }
      if (!mounted) return;
      await VerificationStatusScreen.navigateAfterAuth(
        context,
        fallbackRole: 'buyer',
      );
    } on KisanApiException catch (e) {
      _showMessage(e.message);
    } catch (_) {
      await KisanApiService.instance.startOfflineExploreSession(
        role: 'buyer',
        phone: '9876543211',
        name: 'Demo Retail Buyer',
      );
      if (!mounted) return;
      if (!mounted) return;
      await VerificationStatusScreen.navigateAfterAuth(
        context,
        fallbackRole: 'buyer',
      );
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  void _showInfo(String message) {
    if (!mounted) return;
    ScaffoldMessenger.of(context).hideCurrentSnackBar();
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text(message),
        backgroundColor: Colors.green.shade700,
        behavior: SnackBarBehavior.floating,
      ),
    );
  }

  void _showMessage(String message) {
    if (!mounted) return;

    ScaffoldMessenger.of(context).hideCurrentSnackBar();
    ScaffoldMessenger.of(context)
        .showSnackBar(
      SnackBar(
        content: Text(message),
        backgroundColor:
            Colors.red.shade700,
        behavior:
            SnackBarBehavior.floating,
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor:
          const Color(0xFF080A08),

      body: SafeArea(
        child: SingleChildScrollView(
          padding:
              const EdgeInsets.all(24),

          child: Form(
            key: _formKey,

            child: Column(
              crossAxisAlignment:
                  CrossAxisAlignment.start,

              children: [
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    IconButton(
                      onPressed: _loading
                          ? null
                          : () => Navigator.pop(context),
                      icon: const Icon(
                        Icons.arrow_back_rounded,
                        color: Colors.white,
                      ),
                    ),
                    IconButton(
                      tooltip: 'Cloud Server URL',
                      onPressed: _loading
                          ? null
                          : () => showKisanServerConfigDialog(context),
                      icon: const Icon(
                        Icons.cloud_queue_rounded,
                        color: Colors.white70,
                      ),
                    ),
                  ],
                ),

                const SizedBox(height: 30),

                Center(
                  child: Container(
                    width: 82,
                    height: 82,
                    decoration:
                        BoxDecoration(
                      color:
                          orange.withValues(
                        alpha: .12,
                      ),
                      shape:
                          BoxShape.circle,
                    ),
                    child: const Icon(
                      Icons
                          .storefront_rounded,
                      color: orange,
                      size: 42,
                    ),
                  ),
                ),

                const SizedBox(height: 20),

                const Center(
                  child: Text(
                    'Welcome Back',
                    style: TextStyle(
                      color: Colors.white,
                      fontSize: 29,
                      fontWeight:
                          FontWeight.bold,
                    ),
                  ),
                ),

                const SizedBox(height: 7),

                const Center(
                  child: Text(
                    'Login to your KisanAI buyer account',
                    textAlign:
                        TextAlign.center,
                    style: TextStyle(
                      color: Colors.white54,
                      fontSize: 13,
                    ),
                  ),
                ),

                const SizedBox(height: 38),

                const Text(
                  'Mobile Number',
                  style: TextStyle(
                    color: Colors.white,
                    fontSize: 13,
                    fontWeight:
                        FontWeight.w600,
                  ),
                ),

                const SizedBox(height: 8),

                TextFormField(
                  controller:
                      _usernameController,
                  enabled: !_loading,
                  keyboardType: TextInputType.phone,
                  style:
                      const TextStyle(
                    color: Colors.white,
                  ),
                  validator: (value) {
                    final v = value?.trim() ?? '';
                    if (v.length < 10) {
                      return 'Enter 10-digit mobile number';
                    }

                    return null;
                  },
                  decoration:
                      _inputDecoration(
                    '10-digit mobile (e.g. 9876543211)',
                    Icons
                        .phone_outlined,
                  ),
                ),

                const SizedBox(height: 20),

                const Text(
                  'Password',
                  style: TextStyle(
                    color: Colors.white,
                    fontSize: 13,
                    fontWeight:
                        FontWeight.w600,
                  ),
                ),

                const SizedBox(height: 8),

                TextFormField(
                  controller:
                      _passwordController,
                  enabled: !_loading,
                  obscureText:
                      _hidePassword,
                  style:
                      const TextStyle(
                    color: Colors.white,
                  ),
                  validator: (value) {
                    if (value == null ||
                        value.isEmpty) {
                      return
                          'Enter password';
                    }

                    return null;
                  },
                  onFieldSubmitted: (_) {
                    if (!_loading) {
                      _loginBuyer();
                    }
                  },
                  decoration:
                      _inputDecoration(
                    'Enter password',
                    Icons
                        .lock_outline_rounded,
                    suffix:
                        IconButton(
                      onPressed:
                          _loading
                              ? null
                              : () {
                                  setState(() {
                                    _hidePassword =
                                        !_hidePassword;
                                  });
                                },
                      icon: Icon(
                        _hidePassword
                            ? Icons
                                .visibility_off_outlined
                            : Icons
                                .visibility_outlined,
                        color:
                            Colors.white38,
                      ),
                    ),
                  ),
                ),

                const SizedBox(height: 32),

                SizedBox(
                  width:
                      double.infinity,
                  height: 54,

                  child:
                      ElevatedButton(
                    onPressed:
                        _loading
                            ? null
                            : _loginBuyer,

                    style:
                        ElevatedButton.styleFrom(
                      backgroundColor:
                          orange,
                      foregroundColor:
                          Colors.black,
                      elevation: 0,
                      shape:
                          RoundedRectangleBorder(
                        borderRadius:
                            BorderRadius.circular(
                          15,
                        ),
                      ),
                    ),

                    child: _loading
                        ? const SizedBox(
                            width: 23,
                            height: 23,
                            child:
                                CircularProgressIndicator(
                              color:
                                  Colors.black,
                              strokeWidth:
                                  2.5,
                            ),
                          )
                        : const Text(
                            'Login',
                            style: TextStyle(
                              fontSize: 15,
                              fontWeight:
                                  FontWeight.bold,
                            ),
                          ),
                  ),
                ),

                const SizedBox(height: 22),

                Row(
                  mainAxisAlignment:
                      MainAxisAlignment.center,
                  children: [
                    const Text(
                      "Don't have an account?",
                      style: TextStyle(
                        color: Colors.white54,
                        fontSize: 12,
                      ),
                    ),

                    TextButton(
                      onPressed: _loading
                          ? null
                          : () {
                              Navigator.push(
                                context,
                                MaterialPageRoute(
                                  builder:
                                      (context) =>
                                          const BuyerRegistrationScreen(),
                                ),
                              );
                            },
                      child: const Text(
                        'Register',
                        style: TextStyle(
                          color: orange,
                          fontWeight:
                              FontWeight.bold,
                        ),
                      ),
                    ),
                  ],
                ),

                const SizedBox(height: 12),

                TextButton.icon(
                  onPressed: _loading ? null : _quickDemoBuyerLogin,
                  icon: const Icon(
                    Icons.play_circle_outline_rounded,
                    color: orange,
                    size: 18,
                  ),
                  label: const Text(
                    'Quick Demo / Explore without login',
                    style: TextStyle(
                      color: orange,
                      fontSize: 13,
                      fontWeight: FontWeight.w600,
                    ),
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }

  InputDecoration _inputDecoration(
    String hint,
    IconData icon, {
    Widget? suffix,
  }) {
    return InputDecoration(
      hintText: hint,

      hintStyle:
          const TextStyle(
        color: Colors.white30,
      ),

      prefixIcon:
          Icon(
        icon,
        color: Colors.white38,
      ),

      suffixIcon: suffix,

      filled: true,

      fillColor:
          const Color(0xFF151515),

      border:
          OutlineInputBorder(
        borderRadius:
            BorderRadius.circular(14),
        borderSide:
            BorderSide.none,
      ),

      enabledBorder:
          OutlineInputBorder(
        borderRadius:
            BorderRadius.circular(14),
        borderSide:
            BorderSide(
          color:
              Colors.white.withValues(
            alpha: .06,
          ),
        ),
      ),

      focusedBorder:
          OutlineInputBorder(
        borderRadius:
            BorderRadius.circular(14),
        borderSide:
            const BorderSide(
          color: orange,
          width: 1.2,
        ),
      ),
    );
  }
}