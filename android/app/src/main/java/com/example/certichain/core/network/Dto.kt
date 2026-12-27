package com.example.certichain.core.network

import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable

@Serializable data class LoginRequest(val email: String, val password: String)
@Serializable data class RegisterRequest(
    val email: String, val password: String,
    @SerialName("display_name") val displayName: String, val role: String
)
@Serializable data class TokenResponse(
    @SerialName("access_token") val accessToken: String,
    val role: String,
    @SerialName("display_name") val displayName: String
)

@Serializable data class DiplomaDto(
    val id: String, val hash: String, val status: String, val searchable: Boolean,
    val summary: String? = null, val skills: List<String> = emptyList(),
    @SerialName("degree_title") val degreeTitle: String,
    val issuer: String,
    @SerialName("graduation_date") val graduationDate: String
)
@Serializable data class ConsentRequest(val searchable: Boolean)
@Serializable data class ShareDto(
    @SerialName("qr_payload") val qrPayload: String,
    @SerialName("expires_at") val expiresAt: String
)

@Serializable data class VerifySharedRequest(
    @SerialName("diploma_id") val diplomaId: String, val token: String
)
@Serializable data class ChecksDto(
    @SerialName("hash_matches_payload") val hashMatchesPayload: Boolean,
    @SerialName("exists_on_chain") val existsOnChain: Boolean,
    @SerialName("issuer_matches") val issuerMatches: Boolean,
    @SerialName("not_revoked") val notRevoked: Boolean
)
@Serializable data class DiplomaContentDto(
    @SerialName("student_name") val studentName: String,
    @SerialName("degree_title") val degreeTitle: String,
    val field: String, val level: String, val issuer: String,
    @SerialName("graduation_date") val graduationDate: String,
    val honors: String = "", val courses: List<String> = emptyList()
)
@Serializable data class VerificationDto(
    val verdict: String, val checks: ChecksDto, val diploma: DiplomaContentDto,
    val summary: String? = null, val skills: List<String> = emptyList(),
    @SerialName("tx_hash") val txHash: String
)

@Serializable data class SearchRequest(val query: String, val limit: Int = 10)
@Serializable data class CandidateDto(
    @SerialName("diploma_id") val diplomaId: String, val candidate: String,
    @SerialName("degree_title") val degreeTitle: String, val issuer: String,
    val skills: List<String>, val score: Double, val summary: String? = null
)
@Serializable data class SearchResponse(
    @SerialName("required_skills") val requiredSkills: List<String>,
    val results: List<CandidateDto>
)

@Serializable data class IssueRequest(
    @SerialName("student_email") val studentEmail: String,
    @SerialName("degree_title") val degreeTitle: String,
    val field: String, val level: String,
    @SerialName("graduation_date") val graduationDate: String,
    val honors: String = "", val courses: List<String>
)

/** Contenu du QR de partage */
@Serializable data class QrPayload(val v: Int, val id: String, val h: String, val t: String)