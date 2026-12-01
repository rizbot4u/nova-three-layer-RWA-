const { ethers } = require("ethers");
require("dotenv").config();

const CONTRACT_ADDRESS = "0x24d70d09bf25F090b4029E879eA847674768D085";
const TOKEN_ID = 4;
const RECIPIENT = "0xA4eE963F223C193261d8545e4c4681ED3837af25"; // Sending back to Treasury for settlement

const ABI = [
  "function safeTransferFrom(address from, address to, uint256 tokenId) external",
  "function ownerOf(uint256 tokenId) external view returns (address)"
];

async function transfer() {
  const provider = new ethers.JsonRpcProvider(process.env.BASE_RPC_URL);
  
  // Use the INVESTOR key because they currently own the NFT
  const wallet = new ethers.Wallet(process.env.INVESTOR_PRIVATE_KEY, provider);
  const contract = new ethers.Contract(CONTRACT_ADDRESS, ABI, wallet);

  const currentOwner = await contract.ownerOf(TOKEN_ID);
  console.log(`Current Owner of Token #${TOKEN_ID}:`, currentOwner);

  if (currentOwner.toLowerCase() !== wallet.address.toLowerCase()) {
      console.error("❌ Error: This wallet does not own the NFT.");
      return;
  }

  console.log(`Initiating safeTransferFrom to: ${RECIPIENT}`);
  const tx = await contract.safeTransferFrom(wallet.address, RECIPIENT, TOKEN_ID);
  console.log("Transaction sent:", tx.hash);
  
  const receipt = await tx.wait();
  console.log("✅ Transfer confirmed in block:", receipt.blockNumber);
}

transfer().catch(console.error);
