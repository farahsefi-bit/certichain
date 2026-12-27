package com.example.certichain.presentation.issue

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import androidx.hilt.navigation.compose.hiltViewModel
import androidx.lifecycle.ViewModel
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewModelScope
import com.example.certichain.core.common.AppResult
import com.example.certichain.core.network.*
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.flow.*
import kotlinx.coroutines.launch
import javax.inject.Inject

data class IssueState(val email: String = "", val title: String = "", val field: String = "Informatique",
                      val level: String = "Ingénieur", val date: String = "2026-06-30", val courses: String = "",
                      val loading: Boolean = false, val error: String? = null, val hash: String? = null)

@HiltViewModel
class IssueViewModel @Inject constructor(private val api: CertiChainApi) : ViewModel() {
    private val _ui = MutableStateFlow(IssueState())
    val ui = _ui.asStateFlow()
    fun set(f: (IssueState) -> IssueState) = _ui.update { f(it).copy(error = null) }
    fun submit() = viewModelScope.launch {
        val s = _ui.value
        val courses = s.courses.lines().map { it.trim() }.filter { it.isNotEmpty() }
        if (s.email.isBlank() || s.title.isBlank() || courses.isEmpty()) {
            _ui.update { it.copy(error = "Email, titre et au moins un cours sont obligatoires") }; return@launch
        }
        _ui.update { it.copy(loading = true) }
        val req = IssueRequest(s.email.trim(), s.title.trim(), s.field, s.level, s.date, "", courses)
        when (val r = safeApiCall { api.issue(req) }) {
            is AppResult.Success -> _ui.update { it.copy(loading = false, hash = r.data.hash) }
            is AppResult.Failure -> _ui.update { it.copy(loading = false, error = "Émission impossible (étudiant inconnu ou serveur)") }
        }
    }
}

@Composable
fun IssueTab(vm: IssueViewModel = hiltViewModel()) {
    val s by vm.ui.collectAsStateWithLifecycle()
    Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
        Text("Émettre un diplôme", style = MaterialTheme.typography.headlineSmall)
        OutlinedTextField(s.email, { v -> vm.set { it.copy(email = v) } }, Modifier.fillMaxWidth(), label = { Text("Email de l'étudiant") })
        OutlinedTextField(s.title, { v -> vm.set { it.copy(title = v) } }, Modifier.fillMaxWidth(), label = { Text("Intitulé du diplôme") })
        OutlinedTextField(s.field, { v -> vm.set { it.copy(field = v) } }, Modifier.fillMaxWidth(), label = { Text("Domaine") })
        OutlinedTextField(s.date, { v -> vm.set { it.copy(date = v) } }, Modifier.fillMaxWidth(), label = { Text("Date (AAAA-MM-JJ)") })
        OutlinedTextField(s.courses, { v -> vm.set { it.copy(courses = v) } }, Modifier.fillMaxWidth(), minLines = 4, label = { Text("Cours (un par ligne)") })
        s.error?.let { Text(it, color = MaterialTheme.colorScheme.error) }
        Button(onClick = vm::submit, enabled = !s.loading, modifier = Modifier.fillMaxWidth()) {
            Text(if (s.loading) "Enregistrement…" else "Émettre sur la blockchain")
        }
        s.hash?.let { Text("✔ Enregistré sur la blockchain\nHash : $it") }
    }
}