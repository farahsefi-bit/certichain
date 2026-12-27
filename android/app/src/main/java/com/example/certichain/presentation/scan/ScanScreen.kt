package com.example.certichain.presentation.scan
import androidx.compose.foundation.background
import android.Manifest
import android.content.pm.PackageManager
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.camera.core.*
import androidx.camera.lifecycle.ProcessCameraProvider
import androidx.camera.view.PreviewView
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalLifecycleOwner
import androidx.compose.ui.unit.dp
import androidx.compose.ui.viewinterop.AndroidView
import androidx.core.content.ContextCompat
import androidx.hilt.navigation.compose.hiltViewModel
import androidx.lifecycle.ViewModel
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewModelScope
import com.example.certichain.core.common.AppResult
import com.example.certichain.core.network.*
import com.example.certichain.core.qr.QrAnalyzer
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.flow.*
import kotlinx.coroutines.launch
import kotlinx.serialization.json.Json
import java.util.concurrent.atomic.AtomicBoolean
import javax.inject.Inject


sealed interface VerifyState {
    data object Idle : VerifyState
    data object Loading : VerifyState
    data class Done(val r: VerificationDto) : VerifyState
    data class Error(val msg: String) : VerifyState
}

@HiltViewModel
class VerifyViewModel @Inject constructor(private val api: CertiChainApi, private val json: Json) : ViewModel() {
    private val _s = MutableStateFlow<VerifyState>(VerifyState.Idle)
    val state = _s.asStateFlow()

    fun onQr(raw: String) = viewModelScope.launch {
        val p = runCatching { json.decodeFromString<QrPayload>(raw) }.getOrNull()
        if (p == null || p.v != 1) { _s.value = VerifyState.Error("Ce QR code n'est pas un diplôme CertiChain."); return@launch }
        _s.value = VerifyState.Loading
        _s.value = when (val r = safeApiCall { api.verifyShared(VerifySharedRequest(p.id, p.t)) }) {
            is AppResult.Success -> VerifyState.Done(r.data)
            is AppResult.Failure -> VerifyState.Error("Jeton invalide, expiré, ou serveur injoignable")
        }
    }
    fun reset() { _s.value = VerifyState.Idle }
}

@Composable
fun ScanTab(vm: VerifyViewModel = hiltViewModel()) {
    val state by vm.state.collectAsStateWithLifecycle()
    when (val s = state) {
        VerifyState.Idle -> CameraScan(onQr = vm::onQr)
        VerifyState.Loading -> Box(Modifier.fillMaxSize(), Alignment.Center) { CircularProgressIndicator() }
        is VerifyState.Error -> Column(Modifier.fillMaxSize().padding(24.dp), Arrangement.Center, Alignment.CenterHorizontally) {
            Text(s.msg, color = MaterialTheme.colorScheme.error)
            Button(onClick = vm::reset) { Text("Scanner à nouveau") }
        }
        is VerifyState.Done -> ResultView(s.r, vm::reset)
    }
}

@Composable
fun ResultView(r: VerificationDto, onAgain: () -> Unit) {
    val (color, label) = when (r.verdict) {
        "VALID" -> Color(0xFF2E7D32) to "✔ DIPLÔME AUTHENTIQUE"
        "REVOKED" -> Color(0xFFEF6C00) to "⚠ DIPLÔME RÉVOQUÉ"
        else -> Color(0xFFC62828) to "✖ DIPLÔME FALSIFIÉ OU INCONNU"
    }
    Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState())) {
        Box(Modifier.fillMaxWidth().background(color).padding(20.dp)) {
            Text(label, color = Color.White, style = MaterialTheme.typography.titleLarge)
        }
        Column(Modifier.padding(16.dp)) {
            Text("Contrôles", style = MaterialTheme.typography.titleMedium)
            CheckRow("Contenu intact", r.checks.hashMatchesPayload)
            CheckRow("Enregistré sur la blockchain", r.checks.existsOnChain)
            CheckRow("Émetteur autorisé", r.checks.issuerMatches)
            CheckRow("Non révoqué", r.checks.notRevoked)
            if (r.verdict != "INVALID") {
                Spacer(Modifier.height(12.dp))
                Text(r.diploma.studentName, style = MaterialTheme.typography.titleLarge)
                Text(r.diploma.degreeTitle)
                Text("${r.diploma.issuer} · ${r.diploma.graduationDate} · ${r.diploma.honors}")
                r.summary?.let { Spacer(Modifier.height(8.dp)); Text("Résumé : $it") }
                if (r.skills.isNotEmpty()) Text("Compétences : " + r.skills.joinToString(", "))
                Text("Cours : " + r.diploma.courses.joinToString(", "), style = MaterialTheme.typography.bodySmall)
                Text("Transaction : ${r.txHash.take(18)}…", style = MaterialTheme.typography.bodySmall)
            }
            Spacer(Modifier.height(12.dp))
            Button(onClick = onAgain, modifier = Modifier.fillMaxWidth()) { Text("Scanner un autre diplôme") }
        }
    }
}

@Composable private fun CheckRow(label: String, ok: Boolean) =
    Text((if (ok) "✔ " else "✖ ") + label, color = if (ok) Color(0xFF2E7D32) else Color(0xFFC62828))

@Composable
fun CameraScan(onQr: (String) -> Unit) {
    val ctx = LocalContext.current
    val owner = LocalLifecycleOwner.current
    var granted by remember { mutableStateOf(ContextCompat.checkSelfPermission(ctx, Manifest.permission.CAMERA) == PackageManager.PERMISSION_GRANTED) }
    val launcher = rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) { granted = it }
    LaunchedEffect(Unit) { if (!granted) launcher.launch(Manifest.permission.CAMERA) }
    if (!granted) {
        Column(Modifier.fillMaxSize().padding(24.dp), Arrangement.Center, Alignment.CenterHorizontally) {
            Text("La caméra est nécessaire pour scanner un QR.")
            Button(onClick = { launcher.launch(Manifest.permission.CAMERA) }) { Text("Autoriser la caméra") }
        }
        return
    }
    val handled = remember { AtomicBoolean(false) }
    AndroidView(modifier = Modifier.fillMaxSize(), factory = { c ->
        val pv = PreviewView(c)
        val f = ProcessCameraProvider.getInstance(c)
        f.addListener({
            val provider = f.get()
            val preview = Preview.Builder().build().also { it.setSurfaceProvider(pv.surfaceProvider) }
            val analysis = ImageAnalysis.Builder().setBackpressureStrategy(ImageAnalysis.STRATEGY_KEEP_ONLY_LATEST).build()
                .also { it.setAnalyzer(ContextCompat.getMainExecutor(c), QrAnalyzer { t -> if (handled.compareAndSet(false, true)) onQr(t) }) }
            provider.unbindAll()
            provider.bindToLifecycle(owner, CameraSelector.DEFAULT_BACK_CAMERA, preview, analysis)
        }, ContextCompat.getMainExecutor(c))
        pv
    })
}