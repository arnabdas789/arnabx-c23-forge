module Main where
hashRepo :: String -> Int
hashRepo = sum . map fromEnum
main :: IO ()
main = putStrLn $ "[Haskell] arnabx-c23-forge Pure Checksum: " ++ show (hashRepo "arnabx-c23-forge")
