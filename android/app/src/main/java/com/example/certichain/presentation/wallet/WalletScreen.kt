package com.example.certichain.presentation.wallet

import androidx.compose.foundation.Image
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.unit.dp
import androidx.hilt.navigation.compose.hiltViewModel
import androidx.lifecycle.ViewModel
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewModelScope
import com.example.certichain.core.common.AppResult
import com.example.certichain.core.network.*
import com.example.certichain.core.qr.QrGenerator
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.flow.*
import kotlinx.coroutines.launch
import javax.inject.Inject

data class WalletState(val loading: Boolean = false, val items: List<DiplomaDto> = emptyList(),
                       val error: String? = null, val qr: String? = null, val qrExpires: String? = null)

@HiltViewModel
class WalletViewModel @Inject constructor(private val api: CertiChainApi) : ViewModel() {
    private val _ui = MutableStateFlow(WalletState())
    val ui = _ui.asStateFlow()
    init { refresh() }

    fun refresh() = viewModelScope.launch {
        _ui.update { it.copy(loading = true, error = null) }
        when (val r = safeApiCall { api.myDiplomas() }) {
            is AppResult.Success -> _ui.update { it.copy(loading = false, items = r.data) }
            is AppResult.Failure -> _ui.update { it.copy(loading = false, error = "Serveur injoignable") }
        }
    }
    fun consent(id: String, v: Boolean) = viewModelScope.launch {
        safeApiCall { api.consent(id, ConsentRequest(v)) }; refresh()
    }
    fun share(id: String) = viewModelScope.launch {
        when (val r = safeApiCall { api.share(id) }) {
            is AppResult.Success -> _ui.update { it.copy(qr = r.data.qrPayload, qrExpires = r.data.expiresAt) }
            is AppResult.Failure -> _ui.update { it.copy(error = "QR impossible") }
        }
    }
    fun closeQr() = _ui.update { it.copy(qr = null) }
}

@Composable
fun WalletScreen(vm: WalletViewModel = hiltViewModel()) {
    val s by vm.ui.collectAsStateWithLifecycle()
    Column(Modifier.fillMaxSize().padding(16.dp)) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Text("Mes diplômes", style = MaterialTheme.typography.headlineSmall, modifier = Modifier.weight(1f))
            TextButton(onClick = vm::refresh) { Text("Actualiser") }
        }
        if (s.loading) LinearProgressIndicator(Modifier.fillMaxWidth())
        s.error?.let { Text(it, color = MaterialTheme.colorScheme.error) }
        LazyColumn(verticalArrangement = Arrangement.spacedBy(12.dp)) {
            items(s.items) { d ->
                Card(Modifier.fillMaxWidth()) {
                    Column(Modifier.padding(16.dp)) {
                        Text(d.degreeTitle, style = MaterialTheme.typography.titleMedium)
                        Text("${d.issuer} · ${d.graduationDate}")
                        Text("Statut : ${d.status}",
                            color = if (d.status == "ISSUED") MaterialTheme.colorScheme.primary else MaterialTheme.colorScheme.error)
                        d.summary?.let { Spacer(Modifier.height(6.dp)); Text(it, style = MaterialTheme.typography.bodySmall) }
                        if (d.skills.isNotEmpty()) Text("Compétences : " + d.skills.joinToString(", "),
                            style = MaterialTheme.typography.bodySmall)
                        Row(verticalAlignment = Alignment.CenterVertically) {
                            Text("Visible dans la recherche", Modifier.weight(1f))
                            Switch(checked = d.searchable, onCheckedChange = { vm.consent(d.id, it) })
                        }
                        Button(onClick = { vm.share(d.id) }, modifier = Modifier.fillMaxWidth()) { Text("Partager (QR)") }
                    }
                }
            }
        }
    }
    s.qr?.let { payload ->
        val bmp = remember(payload) { QrGenerator.generate(payload) }
        AlertDialog(onDismissRequest = vm::closeQr,
            confirmButton = { TextButton(onClick = vm::closeQr) { Text("Fermer") } },
            title = { Text("QR de partage") },
            text = { Column(horizontalAlignment = Alignment.CenterHorizontally) {
                Image(bmp.asImageBitmap(), "QR code", Modifier.size(260.dp))
                Text("Valable jusqu'au ${s.qrExpires?.take(16)?.replace('T', ' ')} (UTC)", style = MaterialTheme.typography.bodySmall)
            } })
    }
}