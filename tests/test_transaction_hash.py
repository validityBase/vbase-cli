"""Regression tests for transaction hashes returned by commitment services."""

import json
import unittest
from unittest.mock import patch

from click.testing import CliRunner
from hexbytes import HexBytes
from parameterized import parameterized

from vbasecli.cli import cli


class TestTransactionHash(unittest.TestCase):
    """Check add-object output for both commitment service implementations."""

    @parameterized.expand(
        [
            ("forwarder", "0x" + "ab" * 32, "0x" + "ab" * 32),
            ("web3", HexBytes("0x" + "ab" * 32), "ab" * 32),
            ("web3", bytes.fromhex("ab" * 32), "ab" * 32),
        ]
    )
    def test_add_object_serializes_transaction_hash(self, service, tx_hash, expected):
        """The CLI prints a JSON receipt instead of failing after stamping."""
        object_cid = "0x" + "01" * 32
        config = dict.fromkeys(
            [
                "VBASE_API_KEY",
                "VBASE_COMMITMENT_SERVICE_ADDRESS",
                "VBASE_COMMITMENT_SERVICE_NODE_RPC_URL",
                "VBASE_COMMITMENT_SERVICE_PRIVATE_KEY",
                "VBASE_FORWARDER_URL",
            ]
        )
        if service == "forwarder":
            config["VBASE_FORWARDER_URL"] = "http://localhost:3000/forwarder/"
            config["VBASE_API_KEY"] = "test"
            service_class = "ForwarderCommitmentService"
        else:
            config["VBASE_COMMITMENT_SERVICE_NODE_RPC_URL"] = "http://localhost:8545"
            config["VBASE_COMMITMENT_SERVICE_ADDRESS"] = "0x" + "02" * 20
            service_class = "Web3HTTPCommitmentService"

        with (
            patch("vbasecli.cli.load_config", return_value=config),
            patch(f"vbasecli.cli.{service_class}") as commitment_service,
            patch("vbasecli.cli.VBaseClient") as client,
        ):
            client.return_value.add_object.return_value = {
                "objectCid": object_cid,
                "transactionHash": tx_hash,
            }
            result = CliRunner().invoke(
                cli, ["commitment-service", "add-object", "--object-cid", object_cid]
            )
            self.assertEqual(result.exit_code, 0, msg=str(result.exception))
            client.assert_called_once_with(commitment_service.return_value)
            client.return_value.add_object.assert_called_once_with(object_cid)
        receipt = json.loads(result.output.split("Added object = ", 1)[1])
        self.assertEqual(receipt["transactionHash"], expected)
        self.assertEqual(receipt["objectCid"], object_cid)
