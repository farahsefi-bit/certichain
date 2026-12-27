package com.example.certichain.core.network

import retrofit2.http.*

interface CertiChainApi {
    @POST("auth/login") suspend fun login(@Body b: LoginRequest): TokenResponse
    @GET("diplomas/mine") suspend fun myDiplomas(): List<DiplomaDto>
    @POST("diplomas") suspend fun issue(@Body b: IssueRequest): DiplomaDto
    @POST("diplomas/{id}/share") suspend fun share(@Path("id") id: String): ShareDto
    @PATCH("diplomas/{id}/consent") suspend fun consent(@Path("id") id: String, @Body b: ConsentRequest): DiplomaDto
    @POST("verify/shared") suspend fun verifyShared(@Body b: VerifySharedRequest): VerificationDto
    @POST("search") suspend fun search(@Body b: SearchRequest): SearchResponse
}