const { expect } = require("chai");
const { ethers } = require("hardhat");

describe("DiplomaRegistry", () => {
  let registry, owner, univ, univ2, other;
  const H = ethers.sha256(ethers.toUtf8Bytes("diploma-1"));

  beforeEach(async () => {
    [owner, univ, univ2, other] = await ethers.getSigners();
    const F = await ethers.getContractFactory("DiplomaRegistry");
    registry = await F.deploy(owner.address);
    await registry.addIssuer(univ.address);
  });

  it("seul le owner peut ajouter un émetteur", async () => {
    await expect(registry.connect(other).addIssuer(other.address))
      .to.be.revertedWithCustomError(registry, "OwnableUnauthorizedAccount");
  });

  it("un non-émetteur ne peut pas émettre", async () => {
    await expect(registry.connect(other).issue(H))
      .to.be.revertedWithCustomError(registry, "NotIssuer");
  });

  it("émission puis vérification", async () => {
    await registry.connect(univ).issue(H);
    const [exists, issuer, issuedAt, revoked] = await registry.verify(H);
    expect(exists).to.equal(true);
    expect(issuer).to.equal(univ.address);
    expect(issuedAt).to.be.gt(0n);
    expect(revoked).to.equal(false);
  });

  it("refuse une double émission du même hash", async () => {
    await registry.connect(univ).issue(H);
    await expect(registry.connect(univ).issue(H))
      .to.be.revertedWithCustomError(registry, "AlreadyIssued");
  });

  it("hash inconnu : exists = false", async () => {
    const [exists] = await registry.verify(ethers.sha256(ethers.toUtf8Bytes("x")));
    expect(exists).to.equal(false);
  });

  it("l'émetteur peut révoquer, une seule fois", async () => {
    await registry.connect(univ).issue(H);
    await registry.connect(univ).revoke(H);
    const [, , , revoked, revokedAt] = await registry.verify(H);
    expect(revoked).to.equal(true);
    expect(revokedAt).to.be.gt(0n);
    await expect(registry.connect(univ).revoke(H))
      .to.be.revertedWithCustomError(registry, "AlreadyRevoked");
  });

  it("un autre émetteur ne peut pas révoquer", async () => {
    await registry.addIssuer(univ2.address);
    await registry.connect(univ).issue(H);
    await expect(registry.connect(univ2).revoke(H))
      .to.be.revertedWithCustomError(registry, "NotRecordIssuer");
  });

  it("révoquer un hash inconnu échoue", async () => {
    await expect(registry.connect(univ).revoke(H))
      .to.be.revertedWithCustomError(registry, "UnknownDiploma");
  });

  it("un émetteur retiré garde ses anciens diplômes valides", async () => {
    await registry.connect(univ).issue(H);
    await registry.removeIssuer(univ.address);
    const [exists, , , revoked] = await registry.verify(H);
    expect(exists).to.equal(true);
    expect(revoked).to.equal(false);
    await expect(registry.connect(univ).issue(ethers.sha256(ethers.toUtf8Bytes("n"))))
      .to.be.revertedWithCustomError(registry, "NotIssuer");
  });
});