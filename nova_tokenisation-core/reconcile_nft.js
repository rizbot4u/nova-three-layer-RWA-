require("dotenv").config();
const { ethers } = require("ethers");

const RPC_URL = process.env.BASE_RPC_URL || "https://mainnet.base.org";
const CONTRACT_ADDRESS = "0x24d70d09bf25F090b4029E879eA847674768D085";
const TOKEN_ID = 4;
const EXPECTED_TX = "0xee2c4d38768a27606829098cb767b9bd4778d92993fab0def7597aa2b0ddd8a0";

const ABI = [
  "function ownerOf(uint256 tokenId) external view returns (address)",
  "function tokenURI(uint256 tokenId) external view returns (string)",
  "function owner() external view returns (address)",
  "event AssetNFTMinted(uint256 indexed tokenId, address indexed recipient, string tokenURI)"
];

async function main() {
  const provider = new ethers.JsonRpcProvider(RPC_URL);
  const contract = new ethers.Contract(CONTRACT_ADDRESS, ABI, provider);

  const [contractOwner, tokenOwner, uri, receipt] = await Promise.all([
    contract.owner(),
    contract.ownerOf(TOKEN_ID),
    contract.tokenURI(TOKEN_ID),
    provider.getTransactionReceipt(EXPECTED_TX),
  ]);

  console.log("Contract:", CONTRACT_ADDRESS);
  console.log("Contract Owner:", contractOwner);
  console.log(`Token #${TOKEN_ID} Owner:`, tokenOwner);
  console.log(`Token #${TOKEN_ID} URI:`, uri);
  console.log("Mint Tx Status:", receipt ? (receipt.status === 1 ? "SUCCESS" : "FAILED") : "NOT FOUND");
  console.log("Mint Block:", receipt ? receipt.blockNumber : "N/A");

  if (uri.startsWith("ipfs://")) {
    const cid = uri.replace("ipfs://", "");
    const gatewayUrl = `https://gateway.pinata.cloud/ipfs/${cid}`;
    try {
      const res = await fetch(gatewayUrl);
      const text = await res.text();
      const parsed = JSON.parse(text);
      console.log("Metadata Name:", parsed.name);
      console.log("Metadata Image:", parsed.image);
      console.log("Attributes:", JSON.stringify(parsed.attributes));
    } catch (err) {
      console.log("Metadata fetch/parse check:", err.message);
    }
  }
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
