package com.example.certichain.presentation.search

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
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

data class SearchState(val query: String = "", val loading: Boolean = false, val error: String? = null,
                       val required: List<String> = emptyList(), val results: List<CandidateDto> = emptyList(), val searched: Boolean = false)

@HiltViewModel
class SearchViewModel @Inject constructor(private val api: CertiChainApi) : ViewModel() {
    private val _ui = MutableStateFlow(SearchState())
    val ui = _ui.asStateFlow()
    fun onQuery(q: String) = _ui.update { it.copy(query = q) }
    fun search() = viewModelScope.launch {
        val q = _ui.value.query.trim()
        if (q.length < 3) { _ui.update { it.copy(error = "3 caractères minimum") }; return@launch }
        _ui.update { it.copy(loading = true, error = null) }
        when (val r = safeApiCall { api.search(SearchRequest(q)) }) {
            is AppResult.Success -> _ui.update { it.copy(loading = false, results = r.data.results, required = r.data.requiredSkills, searched = true) }
            is AppResult.Failure -> _ui.update { it.copy(loading = false, error = "Recherche impossible") }
        }
    }
}

@Composable
fun SearchTab(vm: SearchViewModel = hiltViewModel()) {
    val s by vm.ui.collectAsStateWithLifecycle()
    Column(Modifier.fillMaxSize().padding(16.dp)) {
        OutlinedTextField(s.query, vm::onQuery, Modifier.fillMaxWidth(),
            label = { Text("Ex. : compétences en intelligence artificielle et cybersécurité") })
        Button(onClick = vm::search, enabled = !s.loading, modifier = Modifier.fillMaxWidth()) { Text("Rechercher") }
        if (s.loading) LinearProgressIndicator(Modifier.fillMaxWidth())
        s.error?.let { Text(it, color = MaterialTheme.colorScheme.error) }
        if (s.required.isNotEmpty()) Text("Compétences comprises : " + s.required.joinToString(", "))
        if (s.searched && s.results.isEmpty()) Text("Aucun profil visible ne correspond.")
        LazyColumn(verticalArrangement = Arrangement.spacedBy(8.dp)) {
            items(s.results) { c ->
                Card(Modifier.fillMaxWidth()) { Column(Modifier.padding(12.dp)) {
                    Text(c.candidate, style = MaterialTheme.typography.titleMedium)
                    Text("${c.degreeTitle} — ${c.issuer}")
                    LinearProgressIndicator(progress = { c.score.toFloat().coerceIn(0f, 1f) }, modifier = Modifier.fillMaxWidth())
                    Text("Score ${(c.score * 100).toInt()} % · " + c.skills.joinToString(", "), style = MaterialTheme.typography.bodySmall)
                } }
            }
        }
    }
}