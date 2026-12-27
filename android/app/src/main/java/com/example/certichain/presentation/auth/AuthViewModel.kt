package com.example.certichain.presentation.auth

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.example.certichain.core.common.AppError
import com.example.certichain.core.common.AppResult
import com.example.certichain.core.network.CertiChainApi
import com.example.certichain.core.network.LoginRequest
import com.example.certichain.core.network.safeApiCall
import com.example.certichain.core.storage.SecureTokenStore
import com.example.certichain.core.storage.Session
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.flow.*
import kotlinx.coroutines.launch
import javax.inject.Inject

data class AuthUiState(val loading: Boolean = false, val error: String? = null)

@HiltViewModel
class AuthViewModel @Inject constructor(
    private val api: CertiChainApi,
    private val store: SecureTokenStore
) : ViewModel() {

    private val _ui = MutableStateFlow(AuthUiState())
    val ui: StateFlow<AuthUiState> = _ui.asStateFlow()

    /** null tant que non connecté : la navigation réagit à ce flux */
    val session: StateFlow<Session?> =
        store.session.stateIn(viewModelScope, SharingStarted.Eagerly, null)

    fun login(email: String, password: String) {
        if (email.isBlank() || password.length < 8) {
            _ui.value = AuthUiState(error = "Email requis et mot de passe de 8 caractères minimum"); return
        }
        viewModelScope.launch {
            _ui.value = AuthUiState(loading = true)
            when (val r = safeApiCall { api.login(LoginRequest(email.trim(), password)) }) {
                is AppResult.Success -> {
                    store.save(Session(r.data.accessToken, r.data.role, r.data.displayName))
                    _ui.value = AuthUiState()
                }
                is AppResult.Failure -> _ui.value = AuthUiState(error = (r.error as? AppError.Validation)?.message
                    ?: "Erreur inattendue")
            }
        }
    }

    fun logout() = viewModelScope.launch { store.clear() }
}