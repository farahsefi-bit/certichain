package com.example.certichain.core.common

sealed interface AppError {
    data class Validation(val message: String) : AppError
    data class NotFound(val what: String) : AppError
    data class Unknown(val cause: Throwable? = null) : AppError
}