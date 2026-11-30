const { ethers } = require("ethers");
const solc = require("solc");
const fs = require("fs");
const path = require("path");
require("dotenv").config();

const contractSource = `
// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import "@openzeppelin/contracts/token/ERC721/extensions/ERC721URIStorage.sol";
import "@openzeppelin/contracts/access/Ownable.sol";

contract NovaAssetNFT is ERC721URIStorage, Ownable {
    uint256 private _nextTokenId = 1;

    event AssetNFTMinted(uint256 indexed tokenId, address indexed recipient, string tokenURI);

    constructor(address initialOwner) ERC721("Nova Asset NFT", "NOVA-NFT") Ownable(initialOwner) {}

    function safeMint(address recipient, string memory uri) external onlyOwner returns (uint256) {
        require(recipient != address(0), "Invalid recipient");
        require(bytes(uri).length > 0, "URI required");
        uint256 tokenId = _nextTokenId++;
        _safeMint(recipient, tokenId);
        _setTokenURI(tokenId, uri);
        emit AssetNFTMinted(tokenId, recipient, uri);
        return tokenId;
    }
}
`;

// Your corrected findImports logic
function findImports(importPath) {
    const candidates = [
        path.resolve(__dirname, importPath),
        path.resolve(__dirname, "node_modules", importPath),
    ];

    for (const candidate of candidates) {
        if (fs.existsSync(candidate) && fs.statSync(candidate).isFile()) {
            return { contents: fs.readFileSync(candidate, "utf8") };
        }
    }
    return { error: "File not found: " + importPath };
}

const input = {
    language: "Solidity",
    sources: { "NovaAssetNFT.sol": { content: contractSource } },
    settings: {
        outputSelection: { "*": { "*": ["abi", "evm.bytecode.object"] } },
        optimizer: { enabled: true, runs: 200 }
    }
};

console.log("Compiling contract...");
const output = JSON.parse(solc.compile(JSON.stringify(input), { import: findImports }));

if (output.errors && output.errors.some(e => e.severity === 'error')) {
    console.error("Compilation Error:", output.errors);
    process.exit(1);
}

const contract = output.contracts["NovaAssetNFT.sol"]["NovaAssetNFT"];
const abi = contract.abi;
const bytecode = contract.evm.bytecode.object;
console.log("✅ Compilation successful!");

async function main() {
    const provider = new ethers.JsonRpcProvider(process.env.BASE_RPC_URL);
    const wallet = new ethers.Wallet(process.env.DEPLOYER_PRIVATE_KEY, provider);

    console.log("Deploying from:", wallet.address);
    const balance = await provider.getBalance(wallet.address);
    console.log("Wallet balance:", ethers.formatEther(balance), "ETH");

    if (balance === 0n) {
        console.error("❌ Error: Wallet has 0 ETH for gas. Please fund it from a Base Sepolia faucet.");
        process.exit(1);
    }

    const factory = new ethers.ContractFactory(abi, bytecode, wallet);
    const nftContract = await factory.deploy(wallet.address);
    await nftContract.waitForDeployment();

    const contractAddress = await nftContract.getAddress();
    console.log(`✅ Nova Asset NFT deployed to: ${contractAddress}`);

    const recipient = process.env.INVESTOR_WALLET;
    // Replace this with your real IPFS metadata URI before Mainnet
    const tokenURI = "ipfs://bafkreib..."; 

    console.log(`Minting NFT to investor: ${recipient}`);
    const tx = await nftContract.safeMint(recipient, tokenURI);
    console.log("⏳ Transaction sent. Hash:", tx.hash);

    const receipt = await tx.wait();
    console.log(`✅ Mint confirmed in block: ${receipt.blockNumber}`);
}

main().catch((error) => {
    console.error("Execution Error:", error);
    process.exitCode = 1;
});
