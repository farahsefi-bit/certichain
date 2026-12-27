package com.example.certichain.core.network

import com.example.certichain.core.common.AppError
import com.example.certichain.core.common.AppResult
import retrofit2.HttpException
import java.io.IOException

suspend fun <T> safeApiCall(block: suspend () -> T): AppResult<T> = try {
    AppResult.Success(block())
} catch (e: HttpException) {
    AppResult.Failure(when (e.code()) {
        401 -> AppError.Validation("Identifiants invalides ou session expirée")
        403 -> AppError.Validation("Accès refusé ou jeton expiré")
        404 -> AppError.NotFound("ressource")
        else -> AppError.Unknown(e)
    })
} catch (e: IOException) {
    AppResult.Failure(AppError.Validation("Serveur injoignable. Vérifie la connexion et l'adresse du backend."))
} catch (e: Exception) {
    AppResult.Failure(AppError.Unknown(e))
}