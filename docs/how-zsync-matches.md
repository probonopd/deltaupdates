<!-- SPDX-License-Identifier: BSD-2-Clause -->
# How zsync matches

The publisher runs `zsyncmake` on the new file. The resulting `.zsync` file
lists, for each block of the new file, a weak rolling checksum and a shortened
strong checksum. The client slides the rolling checksum over its old file (the
seed) one byte at a time, so a block is found at any offset. Blocks it has, it
copies; the others it fetches with HTTP range requests.

Consequences for image builders:

- **Moving is cheap, rewriting is not.** Inserting data in an uncompressed file
  costs about the inserted data plus the blocks at its edges.
- **Compression breaks this.** A changed input byte alters the compressed output
  from there to the end of the compression unit. The unit is the smallest thing
  that can stay the same.
- **Block size.** Smaller blocks find more but make a larger `.zsync` file. In
  the worked example (969 MB ISO): 2048-byte blocks gave 735 MB to download and
  a 3.8 MB control file, 4096-byte blocks 748 MB and 1.9 MB.
- **Shortened checksums.** To stay small, the control file can ask the client to
  match consecutive blocks before it trusts them (the first number of the
  `Hash-Lengths` header). Short isolated matches can then be missed. The
  comparison tool in `research/` does not model this and may find slightly more
  than zsync.
- **Always compare the output.** One zsync2 run with 4096-byte blocks produced a
  file 2048 bytes short. It was not investigated. Publish a checksum and verify
  it on the client.
- The server must support range requests. The number of separate ranges affects
  speed; that was not measured here.
