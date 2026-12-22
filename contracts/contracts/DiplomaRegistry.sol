// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import "@openzeppelin/contracts/access/Ownable.sol";

/// @title Registre de diplômes : stocke uniquement des empreintes (hash), jamais de données personnelles.
contract DiplomaRegistry is Ownable {
    struct Record {
        address issuer;
        uint64 issuedAt;
        bool revoked;
        uint64 revokedAt;
    }

    mapping(address => bool) public isIssuer;
    mapping(bytes32 => Record) private records;

    event IssuerAdded(address indexed issuer);
    event IssuerRemoved(address indexed issuer);
    event DiplomaIssued(bytes32 indexed hash, address indexed issuer, uint64 issuedAt);
    event DiplomaRevoked(bytes32 indexed hash, address indexed issuer, uint64 revokedAt);

    error NotIssuer();
    error AlreadyIssued();
    error UnknownDiploma();
    error AlreadyRevoked();
    error NotRecordIssuer();

    modifier onlyIssuer() {
        if (!isIssuer[msg.sender]) revert NotIssuer();
        _;
    }

    constructor(address initialOwner) Ownable(initialOwner) {}

    function addIssuer(address a) external onlyOwner {
        isIssuer[a] = true;
        emit IssuerAdded(a);
    }

    function removeIssuer(address a) external onlyOwner {
        isIssuer[a] = false;
        emit IssuerRemoved(a);
    }

    function issue(bytes32 h) external onlyIssuer {
        if (records[h].issuedAt != 0) revert AlreadyIssued();
        records[h] = Record(msg.sender, uint64(block.timestamp), false, 0);
        emit DiplomaIssued(h, msg.sender, uint64(block.timestamp));
    }

    function revoke(bytes32 h) external {
        Record storage r = records[h];
        if (r.issuedAt == 0) revert UnknownDiploma();
        if (r.issuer != msg.sender) revert NotRecordIssuer();
        if (r.revoked) revert AlreadyRevoked();
        r.revoked = true;
        r.revokedAt = uint64(block.timestamp);
        emit DiplomaRevoked(h, msg.sender, uint64(block.timestamp));
    }

    function verify(bytes32 h)
        external
        view
        returns (bool exists, address issuer, uint64 issuedAt, bool revoked, uint64 revokedAt)
    {
        Record storage r = records[h];
        return (r.issuedAt != 0, r.issuer, r.issuedAt, r.revoked, r.revokedAt);
    }
}