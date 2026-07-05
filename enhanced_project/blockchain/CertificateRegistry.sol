// SPDX-License-Identifier: MIT
pragma solidity ^0.8.0;

/**
 * CertificateRegistry Smart Contract
 * =====================================================
 * Deployed on Ganache (local Ethereum blockchain).
 *
 * WHAT IT DOES:
 *   - Stores the SHA-256 hash of the actual certificate FILE
 *     permanently on the Ethereum blockchain
 *   - Anyone can verify if a certificate hash exists on-chain
 *   - Any change to the certificate file = different hash = FRAUD DETECTED
 *
 * FLOW:
 *   1. University uploads certificate PDF/image in Django
 *   2. Django reads the file bytes and computes SHA-256 hash
 *   3. Django sends that hash to this contract → storeCertificate()
 *   4. Ganache mines a transaction → returns tx_hash + block_number
 *   5. Both stored in MySQL database
 *   6. Company verifies → Django calls verifyCertificate() on-chain
 * =====================================================
 */

contract CertificateRegistry {

    address public owner;

    struct Certificate {
        string  studentId;
        string  course;
        string  year;
        string  issuedBy;
        uint256 issuedAt;
        bool    exists;
    }

    // fileHash (bytes32 of SHA-256) => Certificate details
    mapping(bytes32 => Certificate) private certificates;

    event CertificateStored(
        bytes32 indexed fileHash,
        string  studentId,
        string  course,
        string  year,
        string  issuedBy,
        uint256 issuedAt
    );

    event CertificateRevoked(bytes32 indexed fileHash);

    modifier onlyOwner() {
        require(msg.sender == owner, "Only owner can call this");
        _;
    }

    constructor() {
        owner = msg.sender;
    }

    /**
     * storeCertificate
     * Called by Django when a certificate file is uploaded.
     * _fileHash = SHA-256 of the actual certificate file bytes (as bytes32)
     */
    function storeCertificate(
        bytes32 _fileHash,
        string memory _studentId,
        string memory _course,
        string memory _year,
        string memory _issuedBy
    ) public onlyOwner {
        require(!certificates[_fileHash].exists, "Already registered on blockchain");

        certificates[_fileHash] = Certificate({
            studentId: _studentId,
            course:    _course,
            year:      _year,
            issuedBy:  _issuedBy,
            issuedAt:  block.timestamp,
            exists:    true
        });

        emit CertificateStored(_fileHash, _studentId, _course, _year, _issuedBy, block.timestamp);
    }

    /**
     * verifyCertificate
     * Called by Django when a company wants to verify a certificate.
     * Pass the SHA-256 hex of the certificate file.
     * Returns all on-chain details — if exists=false, certificate is FAKE.
     */
    function verifyCertificate(bytes32 _fileHash)
        public view
        returns (
            bool   exists,
            string memory studentId,
            string memory course,
            string memory year,
            string memory issuedBy,
            uint256 issuedAt
        )
    {
        Certificate memory c = certificates[_fileHash];
        return (c.exists, c.studentId, c.course, c.year, c.issuedBy, c.issuedAt);
    }

    /**
     * revokeCertificate
     * Owner can revoke a certificate (mark as invalid).
     */
    function revokeCertificate(bytes32 _fileHash) public onlyOwner {
        require(certificates[_fileHash].exists, "Certificate not found");
        delete certificates[_fileHash];
        emit CertificateRevoked(_fileHash);
    }
}
